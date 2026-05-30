# =============================================================================
# migrate_chromadb.py
# Fix ChromaDB databases for chromadb 0.5.0 compatibility
#
# Two fixes applied:
#   1. max_seq_id.seq_id: INTEGER -> BLOB (8-byte big-endian)
#   2. index_metadata.pickle: dict -> PersistentData object
# =============================================================================

import os
import sys
import glob
import sqlite3
import shutil
import pickle
from datetime import datetime


# ---------------------------------------------------------------------------
# 1. Fix SQLite seq_id format
# ---------------------------------------------------------------------------
def migrate_sqlite(db_path: str) -> bool:
    """Convert max_seq_id.seq_id from INTEGER to BLOB (8-byte big-endian)."""
    if not os.path.isfile(db_path):
        print(f"  [WARN] File not found: {db_path}")
        return False

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    try:
        cur.execute("PRAGMA table_info(max_seq_id)")
        columns = {row[1]: row[2] for row in cur.fetchall()}

        if "seq_id" not in columns:
            print("  [WARN] No 'seq_id' column in max_seq_id")
            return False

        current_type = columns["seq_id"].upper()
        print(f"  SQLite seq_id type: {current_type}")

        if current_type == "BLOB":
            print("  [OK] SQLite already migrated")
            return False

        # Read, recreate, convert
        cur.execute("SELECT segment_id, seq_id FROM max_seq_id")
        rows = cur.fetchall()
        print(f"  Found {len(rows)} segment(s)")

        cur.execute("DROP TABLE IF EXISTS max_seq_id_old")
        cur.execute("ALTER TABLE max_seq_id RENAME TO max_seq_id_old")
        cur.execute("""
            CREATE TABLE max_seq_id (
                segment_id TEXT PRIMARY KEY,
                seq_id BLOB NOT NULL DEFAULT x'0000000000000000'
            )
        """)

        for seg_id, seq_id in rows:
            if isinstance(seq_id, int):
                blob_value = seq_id.to_bytes(8, byteorder="big")
            elif isinstance(seq_id, bytes):
                blob_value = seq_id
            else:
                blob_value = int(seq_id).to_bytes(8, byteorder="big")
            cur.execute(
                "INSERT INTO max_seq_id (segment_id, seq_id) VALUES (?, ?)",
                (seg_id, blob_value),
            )

        cur.execute("DROP TABLE max_seq_id_old")

        # Also fix embeddings_queue if needed
        cur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='embeddings_queue'")
        if cur.fetchone():
            cur.execute("PRAGMA table_info(embeddings_queue)")
            eq_columns = {row[1]: row[2] for row in cur.fetchall()}
            if "seq_id" in eq_columns and eq_columns["seq_id"].upper() != "BLOB":
                print("  Migrating embeddings_queue.seq_id...")
                cur.execute("SELECT seq_id, created_at, operation, topic, id, vector, encoding, metadata FROM embeddings_queue")
                eq_rows = cur.fetchall()

                cur.execute("DROP TABLE IF EXISTS embeddings_queue_old")
                cur.execute("ALTER TABLE embeddings_queue RENAME TO embeddings_queue_old")
                cur.execute("""
                    CREATE TABLE embeddings_queue (
                        seq_id BLOB PRIMARY KEY,
                        created_at REAL NOT NULL DEFAULT 0,
                        operation INTEGER NOT NULL DEFAULT 0,
                        topic TEXT NOT NULL DEFAULT '',
                        id TEXT NOT NULL DEFAULT '',
                        vector BLOB,
                        encoding TEXT,
                        metadata TEXT
                    )
                """)
                for row in eq_rows:
                    old_seq = row[0]
                    if isinstance(old_seq, int):
                        new_seq = old_seq.to_bytes(8, byteorder="big")
                    elif isinstance(old_seq, bytes):
                        new_seq = old_seq
                    else:
                        new_seq = int(old_seq).to_bytes(8, byteorder="big")
                    cur.execute(
                        "INSERT INTO embeddings_queue VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                        (new_seq,) + row[1:],
                    )
                cur.execute("DROP TABLE embeddings_queue_old")
                print(f"  Migrated {len(eq_rows)} embeddings_queue row(s)")

        conn.commit()
        print("  [OK] SQLite migration complete")
        return True

    except Exception as exc:
        conn.rollback()
        print(f"  [FAIL] SQLite migration failed: {exc}")
        raise
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# 2. Fix index_metadata.pickle: dict -> PersistentData
# ---------------------------------------------------------------------------
def migrate_pickle(pickle_path: str) -> bool:
    """Convert index_metadata.pickle from dict to PersistentData object."""
    if not os.path.isfile(pickle_path):
        print(f"  [WARN] Pickle not found: {pickle_path}")
        return False

    with open(pickle_path, "rb") as f:
        data = pickle.load(f)

    if not isinstance(data, dict):
        print(f"  [OK] Pickle already migrated (type={type(data).__name__})")
        return False

    print(f"  Pickle is dict with keys: {list(data.keys())}")
    print(f"  Converting dict -> PersistentData...")

    # Import the class from installed chromadb
    from chromadb.segment.impl.vector.local_persistent_hnsw import PersistentData

    pd = PersistentData(
        dimensionality=data.get("dimensionality"),
        total_elements_added=data.get("total_elements_added", 0),
        max_seq_id=data.get("max_seq_id", 0) or 0,
        id_to_label=data.get("id_to_label", {}),
        label_to_id=data.get("label_to_id", {}),
        id_to_seq_id=data.get("id_to_seq_id", {}),
    )

    # Backup original
    backup = pickle_path + ".bak"
    shutil.copy2(pickle_path, backup)

    # Write converted object
    with open(pickle_path, "wb") as f:
        pickle.dump(pd, f)

    print(f"  [OK] Pickle migrated (dim={pd.dimensionality}, "
          f"total={pd.total_elements_added}, "
          f"labels={len(pd.id_to_label)})")
    return True


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main():
    project_root = os.path.dirname(os.path.abspath(__file__))

    databases = [
        ("Worker 1 (node_0)", os.path.join(project_root, "worker_1", "node_0")),
        ("Worker 2 (node_1)", os.path.join(project_root, "worker_2", "node_1")),
        ("Master (chroma_master)", os.path.join(project_root, "chroma_master")),
    ]

    print("=" * 60)
    print("  ChromaDB 0.5.0 Migration Tool")
    print("  Fix 1: max_seq_id INTEGER -> BLOB")
    print("  Fix 2: index_metadata.pickle dict -> PersistentData")
    print("=" * 60)
    print()

    for label, db_dir in databases:
        print(f"[{label}]")
        print(f"  Dir: {db_dir}")

        if not os.path.isdir(db_dir):
            print("  [SKIP] Directory not found")
            print()
            continue

        # Backup entire directory first time
        backup_dir = db_dir + f".fullbackup_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

        # Fix 1: SQLite
        sqlite_path = os.path.join(db_dir, "chroma.sqlite3")
        migrate_sqlite(sqlite_path)

        # Fix 2: All pickle files in subdirectories
        pickle_files = glob.glob(os.path.join(db_dir, "*", "index_metadata.pickle"))
        for pf in pickle_files:
            print(f"  Pickle: {pf}")
            migrate_pickle(pf)

        print()

    # Verification
    print("=" * 60)
    print("  Verification")
    print("=" * 60)
    import chromadb
    for label, db_dir in databases:
        if not os.path.isdir(db_dir):
            continue
        try:
            client = chromadb.PersistentClient(path=db_dir)
            col = client.get_collection("fashion")
            count = col.count()

            # Try an actual query
            r = col.query(
                query_embeddings=[[0.1] * 512],
                n_results=2,
                include=["distances", "documents"],
            )
            n_results = len(r["ids"][0])
            top_score = r["distances"][0][0] if n_results > 0 else "N/A"

            print(f"  [OK] {label}: {count:,} vectors, "
                  f"test query returned {n_results} results "
                  f"(top score={top_score})")
        except Exception as e:
            print(f"  [FAIL] {label}: {e}")

    print()
    print("Done!")


if __name__ == "__main__":
    main()
