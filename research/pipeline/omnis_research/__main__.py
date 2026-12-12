"""OmnisVox research evidence pipeline v0.1.0 (standard library only)."""
import argparse
import csv
import hashlib
import json
import os
import re
import sqlite3
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS papers (
 paper_key TEXT PRIMARY KEY, doi TEXT, title TEXT NOT NULL, year INTEGER,
 authors TEXT NOT NULL, source TEXT NOT NULL, url TEXT, open_access_url TEXT,
 citation_count INTEGER, discovered_at TEXT NOT NULL, raw_sha256 TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS discoveries (
 paper_key TEXT NOT NULL, search_query TEXT NOT NULL, provider TEXT NOT NULL,
 discovered_at TEXT NOT NULL, UNIQUE(paper_key,search_query,provider),
 FOREIGN KEY(paper_key) REFERENCES papers(paper_key)
);
CREATE TABLE IF NOT EXISTS claims (
 claim_id INTEGER PRIMARY KEY AUTOINCREMENT, paper_key TEXT NOT NULL,
 claim TEXT NOT NULL, metric TEXT, reported_value TEXT, baseline TEXT,
 evidence_type TEXT NOT NULL CHECK(evidence_type IN ('reported','reproduced','proposed')),
 verification_status TEXT NOT NULL DEFAULT 'unreviewed' CHECK(verification_status IN ('unreviewed','needs_review','verified','contradicted')),
 notes TEXT, recorded_at TEXT NOT NULL, FOREIGN KEY(paper_key) REFERENCES papers(paper_key)
);
CREATE TABLE IF NOT EXISTS experiments (
 experiment_id TEXT PRIMARY KEY, project TEXT NOT NULL, paper_key TEXT,
 hypothesis TEXT NOT NULL, dataset TEXT NOT NULL, baseline TEXT NOT NULL,
 metric TEXT NOT NULL, result TEXT,
 outcome TEXT NOT NULL CHECK(outcome IN ('planned','pass','fail','inconclusive')),
 commit_sha TEXT, environment TEXT, artifact_sha256 TEXT, artifact_path TEXT,
 notes TEXT, recorded_at TEXT NOT NULL, FOREIGN KEY(paper_key) REFERENCES papers(paper_key)
);
CREATE TABLE IF NOT EXISTS runs (
 run_id INTEGER PRIMARY KEY AUTOINCREMENT, provider TEXT NOT NULL, query TEXT NOT NULL,
 status TEXT NOT NULL, count INTEGER NOT NULL, details TEXT, run_at TEXT NOT NULL
);
"""

def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")

def connect(path):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path)
    db.execute("PRAGMA foreign_keys=ON")
    db.executescript(SCHEMA)
    return db

def norm_doi(value):
    if not value:
        return None
    value = re.sub(r"^https?://(?:dx\.)?doi\.org/", "", str(value).strip(), flags=re.I)
    return re.sub(r"^doi:\s*", "", value, flags=re.I).strip().lower() or None

def key_for(paper):
    doi = norm_doi(paper.get("doi"))
    if doi:
        return "doi:" + doi
    title = re.sub(r"\W+", " ", paper.get("title", "").lower()).strip()
    digest = hashlib.sha256((title + "|" + str(paper.get("year") or "")).encode()).hexdigest()[:24]
    return "title:" + digest

def map_openalex(p):
    oa = p.get("best_oa_location") or {}
    primary = p.get("primary_location") or {}
    return dict(doi=p.get("doi"), title=p.get("display_name") or p.get("title") or "",
        year=p.get("publication_year"),
        authors=[(a.get("author") or {}).get("display_name", "") for a in p.get("authorships", [])],
        source="openalex", url=p.get("id"),
        open_access_url=oa.get("landing_page_url") or oa.get("pdf_url") or primary.get("landing_page_url"),
        citation_count=p.get("cited_by_count"))

def map_semantic(p):
    return dict(doi=(p.get("externalIds") or {}).get("DOI"), title=p.get("title") or "",
        year=p.get("year"), authors=[a.get("name", "") for a in p.get("authors") or []],
        source="semantic_scholar", url=p.get("url"),
        open_access_url=(p.get("openAccessPdf") or {}).get("url"),
        citation_count=p.get("citationCount"))

def store_paper(db, paper, query, provider):
    if not paper.get("title"):
        return False
    key = key_for(paper)
    raw = json.dumps(paper, sort_keys=True, ensure_ascii=False)
    values = (key, norm_doi(paper.get("doi")), paper["title"], paper.get("year"),
        json.dumps(paper.get("authors") or [], ensure_ascii=False),
        paper.get("source") or provider, paper.get("url"),
        paper.get("open_access_url"), paper.get("citation_count"), now(),
        hashlib.sha256(raw.encode()).hexdigest())
    db.execute("""INSERT INTO papers VALUES (?,?,?,?,?,?,?,?,?,?,?)
      ON CONFLICT(paper_key) DO UPDATE SET
       doi=COALESCE(excluded.doi,papers.doi),
       url=COALESCE(excluded.url,papers.url),
       open_access_url=COALESCE(excluded.open_access_url,papers.open_access_url),
       citation_count=COALESCE(excluded.citation_count,papers.citation_count)""", values)
    db.execute("INSERT OR IGNORE INTO discoveries VALUES (?,?,?,?)", (key,query,provider,now()))
    return True

def get_json(url, headers=None, tries=3):
    request = urllib.request.Request(url, headers={
        "User-Agent": "OmnisVoxResearchPipeline/0.1 (research metadata)",
        **(headers or {})})
    for attempt in range(tries):
        try:
            with urllib.request.urlopen(request, timeout=22) as response:
                return json.load(response)
        except urllib.error.HTTPError as exc:
            if exc.code not in (429,500,502,503,504) or attempt == tries - 1:
                raise
            retry = exc.headers.get("Retry-After", "")
            time.sleep(min(30, int(retry)) if retry.isdigit() else 2**attempt)
        except (TimeoutError, urllib.error.URLError):
            if attempt == tries - 1:
                raise
            time.sleep(2**attempt)

def search(db, provider, query, limit, delay):
    if provider == "openalex":
        params = {"search": query, "per-page": str(limit)}
        if os.getenv("OPENALEX_API_KEY"):
            params["api_key"] = os.environ["OPENALEX_API_KEY"]
        url = "https://api.openalex.org/works?" + urllib.parse.urlencode(params)
        papers = [map_openalex(p) for p in get_json(url).get("results", [])]
    else:
        params = {"query": query, "limit": str(limit),
            "fields": "title,year,authors,externalIds,url,openAccessPdf,citationCount"}
        url = "https://api.semanticscholar.org/graph/v1/paper/search?" + urllib.parse.urlencode(params)
        headers = {"x-api-key": os.environ["SEMANTIC_SCHOLAR_API_KEY"]} if os.getenv("SEMANTIC_SCHOLAR_API_KEY") else {}
        papers = [map_semantic(p) for p in get_json(url, headers).get("data", [])]
    count = sum(store_paper(db, p, query, provider) for p in papers)
    db.execute("INSERT INTO runs(provider,query,status,count,details,run_at) VALUES (?,?,?,?,?,?)",
        (provider,query,"success",count,None,now()))
    db.commit()
    if delay:
        time.sleep(delay)
    return count

def record_claim(db, args):
    if not db.execute("SELECT 1 FROM papers WHERE paper_key=?", (args.paper_key,)).fetchone():
        raise ValueError("Unknown paper_key")
    db.execute("""INSERT INTO claims(paper_key,claim,metric,reported_value,baseline,evidence_type,
       verification_status,notes,recorded_at) VALUES (?,?,?,?,?,?,?,?,?)""",
       (args.paper_key,args.claim,args.metric,args.value,args.baseline,args.type,args.status,args.notes,now()))
    db.commit()

def record_experiment(db, args):
    sha, artifact = None, None
    if args.artifact:
        path = Path(args.artifact).resolve(strict=True)
        if not path.is_file():
            raise ValueError("artifact must be a file")
        sha, artifact = hashlib.sha256(path.read_bytes()).hexdigest(), str(path)
    db.execute("INSERT INTO experiments VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
       (args.id,args.project,args.paper_key,args.hypothesis,args.dataset,args.baseline,
        args.metric,args.result,args.outcome,args.commit,args.environment,sha,artifact,args.notes,now()))
    db.commit()

def export_data(db, out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    for name in ("papers","discoveries","claims","experiments","runs"):
        rows = db.execute(f"SELECT * FROM {name} ORDER BY rowid").fetchall()
        columns = [column[1] for column in db.execute(f"PRAGMA table_info({name})")]
        with (out / f"{name}.csv").open("w", encoding="utf-8", newline="") as output:
            writer = csv.writer(output)
            writer.writerow(columns)
            writer.writerows(rows)
    manifest = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in out.glob("*.csv")}
    (out / "MANIFEST.sha256.json").write_text(json.dumps(manifest,indent=2)+"\n",encoding="utf-8")
    return manifest

def main(argv=None):
    parser = argparse.ArgumentParser(description="Research discovery and evidence ledger")
    parser.add_argument("--db", default="data/research.sqlite3")
    sub = parser.add_subparsers(dest="cmd",required=True)
    p = sub.add_parser("search")
    p.add_argument("query")
    p.add_argument("--provider",choices=["openalex","semantic_scholar"],default="openalex")
    p.add_argument("--limit",type=int,default=10)
    p.add_argument("--delay",type=float,default=1.0)
    p = sub.add_parser("import-json")
    p.add_argument("path")
    p.add_argument("--query",default="imported")
    p = sub.add_parser("list")
    p.add_argument("--limit",type=int,default=30)
    p = sub.add_parser("claim")
    p.add_argument("paper_key")
    p.add_argument("claim")
    p.add_argument("--metric")
    p.add_argument("--value")
    p.add_argument("--baseline")
    p.add_argument("--type",choices=["reported","reproduced","proposed"],default="reported")
    p.add_argument("--status",choices=["unreviewed","needs_review","verified","contradicted"],default="unreviewed")
    p.add_argument("--notes")
    p = sub.add_parser("experiment")
    p.add_argument("id")
    for field in ("project","hypothesis","dataset","baseline","metric"):
        p.add_argument("--"+field,required=True)
    p.add_argument("--outcome",choices=["planned","pass","fail","inconclusive"],default="planned")
    for field in ("paper-key","result","commit","environment","artifact","notes"):
        p.add_argument("--"+field)
    p = sub.add_parser("export")
    p.add_argument("--out",default="exports")
    args = parser.parse_args(argv)
    if args.cmd == "search" and not 1 <= args.limit <= 50:
        parser.error("limit must be 1..50")
    with connect(args.db) as db:
        try:
            if args.cmd == "search":
                print(f"Stored {search(db,args.provider,args.query,args.limit,args.delay)} papers from {args.provider}")
            elif args.cmd == "import-json":
                papers = json.loads(Path(args.path).read_text(encoding="utf-8"))
                if not isinstance(papers,list):
                    raise ValueError("JSON must be a list of normalized papers")
                count = sum(store_paper(db,p,args.query,"import") for p in papers)
                db.commit()
                print(f"Imported {count} papers")
            elif args.cmd == "list":
                for key,title,year,doi in db.execute(
                    "SELECT paper_key,title,year,doi FROM papers ORDER BY discovered_at DESC,paper_key LIMIT ?",
                    (args.limit,)):
                    print(f"{key} | {year or '?'} | {title} | {doi or 'no DOI'}")
            elif args.cmd == "claim":
                record_claim(db,args)
                print("Claim recorded")
            elif args.cmd == "experiment":
                record_experiment(db,args)
                print("Experiment recorded")
            elif args.cmd == "export":
                print("Exported checksummed CSVs:",json.dumps(export_data(db,args.out),indent=2))
        except (ValueError,sqlite3.Error,urllib.error.HTTPError,urllib.error.URLError) as exc:
            print(f"Error: {exc}",file=sys.stderr)
            return 1
    return 0

if __name__ == "__main__":
    sys.exit(main())
