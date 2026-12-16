# -*- coding: utf-8 -*-
"""
tagger_batch.py - 批量打标的"批次记录"与撤销本次打标（差异撤销）（阶段 2，2026-09-14）

职责（**纯数据层，无界面**）：
  1. 每次批量打标生成一个"批次"记录（含**逐条目的 打标前/打标后 标签**），写入
     `data/backup/tagging/打标批次_<时间戳>.json`；
  2. **差异撤销（2026-12-15 P1-10① 方案A）**：按批次明细只撤回本批次造成的标签变更，
     保留打标**后**用户手工做的其他标签修改；
  3. 批次列表 / 读取 / 清理（只保留最近 N 个）。

设计要点（对应《可行性研究报告 v2》§10.5）：
  - 明细结构：`items = [{entry_id, name, before: [标签名], after: [标签名]}]`；
  - 撤销用 `db.set_entry_tags_bulk(..., mode="replace", touch_updated=True)` 一次事务完成
    （`touch_updated=True`：标签确实变了，应当进入当日变更包）；
  - 撤销只把 `undone` 置真并记录时间，**不删除明细文件**（便于事后追溯）；
  - 仅保留最近 `BATCH_KEEP`（默认 10）个批次，避免无限累积。

自测：python -m app.tagger_batch
"""
import json
import os
import re  # 2026-12-15（P1-12）：批次文件名净化
from datetime import datetime

from . import config

BATCH_DIR_NAME = "tagging"          # data/backup/tagging/
BATCH_PREFIX = "打标批次"            # 打标批次_2026-09-14_13-40-00.json
BATCH_KEEP = 10                     # 保留最近 N 个批次

ENGINE_VERSION = "tagger_engine/1 + 词表(tag_dict)"   # 引擎与词表版本标识（写入批次便于追溯）


def batch_dir() -> str:
    """批次明细目录：data/backup/tagging/"""
    return os.path.join(config.data_dir(), config.BACKUP_DIR_NAME, BATCH_DIR_NAME)


def _now_stamp() -> str:
    """2026-09-17（审核 R-4）：统一到 `config.now_stamp()`（文件名用时间戳）。"""
    return config.now_stamp()


def new_batch(options=None, db_path: str = "") -> dict:
    """创建一个空批次对象（未落盘）。

    2026-09-14（阶段 2 增强）：新增 `db_path` 记录**本次打标的目标库文件路径**，
    使「撤销」能回到**正确的库**（批量打标现已支持"目标库＝其他库文件"）。
    """
    return {
        "batch_id": _now_stamp(),
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "engine_version": ENGINE_VERSION,
        "db_path": db_path or "",
        "options": dict(options or {}),
        "stats": {},
        "items": [],
        "undone": False,
        "undone_at": "",
    }


def batch_db_path(path: str) -> str:
    """读取批次记录里的**目标库路径**（供"撤销到正确的库"用；无记录返回空串）。"""
    return (load_batch(path) or {}).get("db_path") or ""


def _safe_batch_id(batch_id) -> str:
    """2026-12-15（P1-12）：批次号文件名净化。

    只保留字母/数字/下划线/连字符（先取 basename 防路径穿越），其余替换为下划线；
    结果为空时回退当前时间戳，确保批次文件始终落在 tagging 目录内且文件名合法。
    """
    raw = os.path.basename(str(batch_id or "").strip())
    safe = re.sub(r"[^0-9A-Za-z_-]", "_", raw).strip("._")
    return safe or _now_stamp()


def _safe_str_list(value) -> list:
    """2026-12-15（P1-12）：仅接受字符串列表，其余返回空列表（用于结构校验）。"""
    if not isinstance(value, list):
        return []
    return [x for x in value if isinstance(x, str)]


def save_batch(batch: dict) -> dict:
    """把批次写入 `data/backup/tagging/`，并清理只保留最近 BATCH_KEEP 个。

    返回 {'ok','path','error','removed'}；失败不抛异常。
    """
    out = {"ok": False, "path": None, "error": None, "removed": 0}
    try:
        d = batch_dir()
        os.makedirs(d, exist_ok=True)
        # 2026-12-15（P1-12）：净化 batch_id，防止异常字符/路径穿越；
        # 同秒重名时自动追加序号，避免覆盖已有批次记录。
        base = _safe_batch_id(batch.get("batch_id") or _now_stamp())
        unique = base
        seq = 1
        path = os.path.join(d, f"{BATCH_PREFIX}_{unique}.json")
        while os.path.exists(path):
            seq += 1
            unique = f"{base}_{seq}"
            path = os.path.join(d, f"{BATCH_PREFIX}_{unique}.json")
        if unique != batch.get("batch_id"):
            batch["batch_id"] = unique
        with open(path, "w", encoding="utf-8") as f:
            json.dump(batch, f, ensure_ascii=False, indent=1)
        out["path"] = path
        out["removed"] = _cleanup_old()
        out["ok"] = True
    except Exception as exc:
        out["error"] = str(exc)
    return out


def _batch_files() -> list:
    """按文件名（含时间戳）升序返回批次文件全路径。"""
    d = batch_dir()
    try:
        return [os.path.join(d, f) for f in sorted(os.listdir(d))
                if f.startswith(BATCH_PREFIX) and f.endswith(".json")]
    except OSError:
        return []


def _cleanup_old(keep: int = BATCH_KEEP) -> int:
    """只保留最近 keep 个批次，返回删除个数（失败静默）。"""
    removed = 0
    for path in (_batch_files()[:-keep] if keep > 0 else _batch_files()):
        try:
            os.remove(path)
            removed += 1
        except OSError:
            pass
    return removed


def load_batch(path: str) -> dict:
    """读取批次文件；失败返回 {}。"""
    try:
        with open(path, "r", encoding="utf-8-sig") as f:
            data = json.loads(f.read())
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def list_batches(limit: int = 20) -> list:
    """列出批次摘要（**最新的在前**）：[{path,batch_id,created_at,total,undone,undone_at,options}]"""
    out = []
    for path in reversed(_batch_files()):
        b = load_batch(path)
        if not b:
            continue
        # 2026-12-15（P1-12）：列表摘要容错，损坏的 items/after 结构不再导致异常
        raw_items = b.get("items")
        items = [it for it in raw_items if isinstance(it, dict)] if isinstance(raw_items, list) else []
        out.append({
            "path": path,
            "batch_id": b.get("batch_id") or os.path.basename(path),
            "created_at": b.get("created_at") or "",
            "total": len(items),
            "tags": sum(len(_safe_str_list(it.get("after"))) for it in items),
            "undone": bool(b.get("undone")),
            "undone_at": b.get("undone_at") or "",
            "options": b.get("options") or {},
        })
        if limit and len(out) >= limit:
            break
    return out


def undo_batch(db, path: str) -> dict:
    """按批次明细**差异撤销**：只撤回本批次造成的标签变更，保留打标后的其他手工修改。

    差异公式（2026-12-15 P1-10① 方案A）：
      本批新增 = after − before；本批移除 = before − after；
      写回结果 = (当前标签 − 本批新增) ∪ 本批移除。

    返回 {'ok','total','restored','skipped','error'}；已撤销过的批次返回 ok=False。
    """
    batch = load_batch(path)
    if not batch:
        return {"ok": False, "error": "批次文件读取失败", "total": 0,
                "restored": 0, "skipped": 0}
    if batch.get("undone"):
        return {"ok": False, "error": "该批次已撤销过（可在明细文件中查看）",
                "total": 0, "restored": 0, "skipped": 0}
    # 2026-12-15（P1-12）：结构校验——items 必须是列表，非 dict 项/非法 before 计入 skipped，
    # 避免 AttributeError 或把非法数据传入标签写入层。
    raw_items = batch.get("items")
    if not isinstance(raw_items, list):
        return {"ok": False, "error": "批次文件明细结构异常（items 不是列表）",
                "total": 0, "restored": 0, "skipped": 0}
    items = raw_items
    # 2026-12-15（P1-10① 方案A 差异恢复）：撤销只撤回本批次造成的标签变更，
    #   保留打标后用户手工做的其他标签修改（不再用 before 整体覆盖当前标签）：
    #   本批新增 = after − before；本批移除 = before − after；
    #   写回结果 = (当前标签 − 本批新增) ∪ 本批移除。
    assignments = {}
    skipped = 0
    for it in items:
        if not isinstance(it, dict):
            skipped += 1
            continue
        try:
            eid = int(it.get("entry_id"))
        except (TypeError, ValueError, OverflowError):
            skipped += 1
            continue
        raw_before = it.get("before")
        if raw_before is None:
            before = []
        elif isinstance(raw_before, list) and all(isinstance(t, str) for t in raw_before):
            before = list(raw_before)
        else:
            skipped += 1
            continue
        # 2026-12-15（P1-10①）：after 同口径校验（缺省/None 视为空列表，非法结构跳过该条）。
        raw_after = it.get("after")
        if raw_after is None:
            after = []
        elif isinstance(raw_after, list) and all(isinstance(t, str) for t in raw_after):
            after = list(raw_after)
        else:
            skipped += 1
            continue
        if db.get_entry(eid) is None:      # 条目已被删除 → 跳过（不报错）
            skipped += 1
            continue
        # 2026-12-15（P1-10① 方案A）：读取条目当前标签，按差异恢复写回。
        current = db.list_entry_tag_names(eid)
        before_set, after_set = set(before), set(after)
        added = {t for t in after if t not in before_set}       # 本批新增的标签
        removed = [t for t in before if t not in after_set]     # 本批移除的旧标签
        new_tags = [t for t in current if t not in added]
        for t in removed:
            if t not in new_tags:
                new_tags.append(t)
        assignments[eid] = new_tags
    try:
        res = db.set_entry_tags_bulk(assignments, mode="replace", touch_updated=True)
    except Exception as exc:
        return {"ok": False, "error": str(exc), "total": len(items),
                "restored": 0, "skipped": skipped}
    batch["undone"] = True
    batch["undone_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    try:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(batch, f, ensure_ascii=False, indent=1)
    except Exception as exc:
        # 2026-12-15（P1-12）：状态写回失败不再静默返回 ok=True，避免状态失真/重复撤销；
        # 此时标签已还原，返回失败并明确告知用户。
        return {"ok": False,
                "error": "标签已还原，但批次撤销状态写回失败：%s" % exc,
                "total": len(items), "restored": res.get("entries", 0),
                "skipped": skipped}
    return {"ok": True, "error": None, "total": len(items),
            "restored": res.get("entries", 0), "skipped": skipped}


def _selftest() -> None:
    """批次记录与撤销本次打标（差异撤销）自测（临时库 + 临时 data 目录）。"""
    import shutil
    import tempfile

    from .database import Database
    from .models import Entry

    tmp = tempfile.mkdtemp(prefix="promptsprite_batch_")
    old_data_dir = config.data_dir
    try:
        config.data_dir = lambda: tmp          # 让批次文件写到临时目录
        db = Database(os.path.join(tmp, "t.db"))
        try:
            did = db.add_domain("根")
            c1 = db.add_category("C1", domain_id=did)
            e1 = db.add_entry(Entry(name="甲", category_id=c1))
            e2 = db.add_entry(Entry(name="乙", category_id=c1))
            e3 = db.add_entry(Entry(name="丙", category_id=c1))
            db.set_entry_tags(e1, ["原有"])
            db.set_entry_tags(e3, ["原有3"])

            # 1. 生成批次：before=打标前、after=打标后
            batch = new_batch({"对象": "仅无标签", "每条例目": 3})
            batch["items"] = [
                {"entry_id": e1, "name": "甲", "before": ["原有"], "after": ["原有", "新A"]},
                {"entry_id": e2, "name": "乙", "before": [], "after": ["新A", "新B"]},
                {"entry_id": e3, "name": "丙", "before": ["原有3"], "after": ["新A"]},
            ]
            batch["stats"] = {"total": 3}
            batch["db_path"] = os.path.join(tmp, "t.db")     # 2026-09-14：目标库路径
            # 实际写入（模拟打标结果）
            db.set_entry_tags_bulk({e1: ["原有", "新A"], e2: ["新A", "新B"], e3: ["新A"]},
                                   mode="replace", touch_updated=False)
            assert sorted(t["name"] for t in db.list_entry_tags(e2)) == ["新A", "新B"]

            # 2. 落盘 + 列表
            res = save_batch(batch)
            assert res["ok"] and os.path.isfile(res["path"]), res
            lst = list_batches()
            assert len(lst) == 1 and lst[0]["total"] == 3 and lst[0]["undone"] is False, lst
            assert lst[0]["tags"] == 5, lst          # 2+2+1
            assert batch_db_path(res["path"]) == os.path.join(tmp, "t.db"), \
                batch_db_path(res["path"])           # 目标库路径可读回

            # 3. 撤销本次打标 → 完全回到打标前
            un = undo_batch(db, res["path"])
            assert un["ok"] and un["restored"] == 3, un
            assert [t["name"] for t in db.list_entry_tags(e1)] == ["原有"]
            assert db.list_entry_tags(e2) == []
            assert [t["name"] for t in db.list_entry_tags(e3)] == ["原有3"]
            # 4. 幂等：重复撤销被拒绝
            assert undo_batch(db, res["path"])["ok"] is False
            assert list_batches()[0]["undone"] is True

            # 3.5 差异撤销（2026-12-15 P1-10① 方案A）：打标后用户又手工增删标签时，
            #     撤销只撤回本批变更，保留其后手工修改，并恢复本批移除的旧标签。
            e4 = db.add_entry(Entry(name="丁", category_id=c1))
            e5 = db.add_entry(Entry(name="戊", category_id=c1))
            db.set_entry_tags(e4, ["旧有"])
            b2 = new_batch({"对象": "差异撤销"})
            b2["batch_id"] = "2026-09-14_12-00-00"
            b2["items"] = [
                # 丁：打标前[旧有] → 本批[旧有, 批增]（本批新增=批增，无移除）；
                #     其后用户手工删掉[旧有]、手工新增[手加] → 当前[手加, 批增]
                {"entry_id": e4, "name": "丁", "before": ["旧有"], "after": ["旧有", "批增"]},
                # 戊：打标前[旧戊] → 本批[批新增]（本批新增=批新增，移除=旧戊）；
                #     其后用户手工新增[手加戊] → 当前[批新增, 手加戊]
                {"entry_id": e5, "name": "戊", "before": ["旧戊"], "after": ["批新增"]},
            ]
            r_b2 = save_batch(b2)
            assert r_b2["ok"], r_b2
            db.set_entry_tags_bulk({e4: ["手加", "批增"], e5: ["批新增", "手加戊"]},
                                   mode="replace", touch_updated=False)
            un_b2 = undo_batch(db, r_b2["path"])
            assert un_b2["ok"] and un_b2["restored"] == 2, un_b2
            # 丁：本批新增"批增"被撤回，手工"手加"保留，手工删除的"旧有"不被擅自恢复
            assert [t["name"] for t in db.list_entry_tags(e4)] == ["手加"], \
                db.list_entry_tag_names(e4)
            # 戊：本批新增"批新增"被撤回，手工"手加戊"保留，本批移除的旧标签"旧戊"恢复
            assert sorted(db.list_entry_tag_names(e5)) == ["手加戊", "旧戊"], \
                db.list_entry_tag_names(e5)

            # 5. 保留份数：超过 BATCH_KEEP 时删除最旧的
            for i in range(BATCH_KEEP + 2):
                b = new_batch()
                b["batch_id"] = "2026-09-14_00-00-%02d" % i
                b["items"] = []
                assert save_batch(b)["ok"]
            files = _batch_files()
            assert len(files) == BATCH_KEEP, len(files)

            # 6. 条目已删除时撤销跳过（不报错）
            b2 = new_batch()
            b2["batch_id"] = "2026-09-14_23-59-59"
            b2["items"] = [{"entry_id": e2, "name": "乙", "before": [], "after": ["x"]}]
            r2 = save_batch(b2)
            db.delete_entry(e2, purge_image=False)
            un2 = undo_batch(db, r2["path"])
            assert un2["ok"] and un2["skipped"] == 1 and un2["restored"] == 0, un2

            # 2026-12-15（P1-10① 方案A）：自测范围补充"差异撤销"（打标后手工增删标签时只回退本批变更）
            print("[打标批次] 生成/落盘/列表/撤销本次打标/差异撤销/幂等/保留份数/条目已删跳过 通过；"
                  "批次目录=%s" % batch_dir())
        finally:
            db.close()
    finally:
        config.data_dir = old_data_dir
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    _selftest()
