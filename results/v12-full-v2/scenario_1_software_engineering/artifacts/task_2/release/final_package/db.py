"""SQLite 连接、建表与种子数据。

设计依据：design.md 第 3 章数据模型、第 4.1 节技术栈。
时间以「自 00:00 起的分钟数」存储，避免时区/字符串比较歧义。

修复记录：
- BUG-01（High，并发重复预订）：连接改为 autocommit（isolation_level=None），
  由业务层显式使用 BEGIN IMMEDIATE 事务串行化「查冲突 + 插入」；
  并新增部分唯一索引 uq_bookings_active_slot 作为数据库层兜底约束。
  同时设置 busy_timeout，使并发写者在锁竞争时等待而非立即报错。
"""
import os
import sqlite3

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "booking.db")

# 营业时间与粒度（design.md A5：08:00-20:00，30 分钟粒度）
OPEN_MIN = 8 * 60      # 480
CLOSE_MIN = 20 * 60    # 1200
SLOT_MINUTES = 30

# 并发写锁等待上限（毫秒）：BEGIN IMMEDIATE 竞争时最多等待 5 秒
BUSY_TIMEOUT_MS = 5000

SEED_ROOMS = [
    ("会议室 A", 8, "3 楼东侧"),
    ("会议室 B", 12, "3 楼西侧"),
    ("会议室 C", 4, "2 楼东侧"),
    ("会议室 D", 20, "1 楼大厅"),
    ("会议室 E", 6, "4 楼北侧"),
]

SCHEMA = """
CREATE TABLE IF NOT EXISTS rooms (
    id       INTEGER PRIMARY KEY AUTOINCREMENT,
    name     TEXT    NOT NULL UNIQUE,
    capacity INTEGER NOT NULL DEFAULT 0,
    location TEXT
);

CREATE TABLE IF NOT EXISTS bookings (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    room_id    INTEGER NOT NULL REFERENCES rooms(id),
    booker     TEXT    NOT NULL,
    date       TEXT    NOT NULL,
    start_min  INTEGER NOT NULL,
    end_min    INTEGER NOT NULL,
    status     TEXT    NOT NULL DEFAULT 'active',
    created_at TEXT    NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_bookings_room_date
    ON bookings(room_id, date, status);
"""

# BUG-01 兜底约束：同一房间、同一天、同一开始时刻只允许一条 active 记录。
# 部分唯一索引（WHERE status='active'）不影响已取消记录。
UNIQUE_INDEX = """
CREATE UNIQUE INDEX IF NOT EXISTS uq_bookings_active_slot
    ON bookings(room_id, date, start_min)
    WHERE status = 'active';
"""

# 历史库若已存在并发产生的重复 active 记录，建唯一索引前先去重（保留最早一条）。
DEDUPE_SQL = """
UPDATE bookings SET status = 'cancelled'
WHERE status = 'active' AND id NOT IN (
    SELECT MIN(id) FROM bookings WHERE status = 'active'
    GROUP BY room_id, date, start_min
);
"""


def get_conn(db_path=None):
    # isolation_level=None → autocommit 模式，事务由业务层显式 BEGIN/COMMIT 控制，
    # 这是 BUG-01 修复的关键：避免 Python 隐式事务与显式 BEGIN IMMEDIATE 冲突。
    conn = sqlite3.connect(db_path or DB_PATH, isolation_level=None, timeout=BUSY_TIMEOUT_MS / 1000.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA busy_timeout = %d" % BUSY_TIMEOUT_MS)
    return conn


def init_db(conn=None, db_path=None):
    """建表并写入种子房间（幂等）。"""
    own = conn is None
    if own:
        conn = get_conn(db_path)
    conn.executescript(SCHEMA)
    cur = conn.execute("SELECT COUNT(*) AS n FROM rooms")
    if cur.fetchone()["n"] == 0:
        conn.executemany(
            "INSERT INTO rooms(name, capacity, location) VALUES (?, ?, ?)",
            SEED_ROOMS,
        )
    # 先清理历史重复数据，再建唯一索引（BUG-01）
    conn.executescript(DEDUPE_SQL)
    conn.executescript(UNIQUE_INDEX)
    conn.commit()
    if own:
        conn.close()
    return conn


if __name__ == "__main__":
    init_db()
    print("initialized", DB_PATH)
