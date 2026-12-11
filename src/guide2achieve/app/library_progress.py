"""Adds achievement progress to the Trophy Room's rows from the Steam files on this computer."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

from guide2achieve.core.progress import ManualProgress, MapEntry, resolve_progress, unknown_progress
from guide2achieve.services.library_db import AchRow
from guide2achieve.steam.schema import load_schema, load_stat_defs, schema_path
from guide2achieve.steam.userstats import load_stat_values, load_unlocks, userstats_path


def attach_progress(achs: list[AchRow], sdir: Path, account_id: int,
                    progress_map: dict[int, dict[str, MapEntry]], manual: ManualProgress | None) -> list[AchRow]:
    """Same rows, in the same order; pending ones of games with local files get `progress`.

    Only the panel clears manual counts: the library can lag behind what Steam has on disk.
    """
    pending = {a.appid for a in achs if a.unlocked_at is None}
    found: dict[tuple[int, str], object] = {}
    read: set[int] = set()
    descs_by_app: dict[int, dict[str, str]] = {}
    for a in achs:
        descs_by_app.setdefault(a.appid, {})[a.api_name] = a.description or ""
    for appid in pending:
        stats_file = userstats_path(sdir, account_id, appid)
        schema = schema_path(sdir, appid)
        if not stats_file.is_file() or not schema.is_file():
            continue
        try:
            defs = load_schema(schema, appid)
            stat_defs = load_stat_defs(schema, appid)
            unlocks = load_unlocks(stats_file)
            values = load_stat_values(stats_file)
        except Exception:  # one unreadable game must not hide the rest of the library
            continue
        descs = descs_by_app.get(appid, {})   # in the library's language
        prog = resolve_progress(defs, stat_defs, values, unlocks, progress_map.get(appid, {}),
                                manual.for_app(appid) if manual else {}, descs=descs)
        for api, p in prog.items():
            found[(appid, api)] = p
        read.add(appid)
    out = []
    for a in achs:
        if a.unlocked_at is not None:
            out.append(a)
        elif (a.appid, a.api_name) in found:
            out.append(replace(a, progress=found[(a.appid, a.api_name)]))
        elif a.appid not in read and (p := unknown_progress(a.description or "")) is not None:
            out.append(replace(a, progress=p))   # no local files: the description is all there is
        else:
            out.append(a)
    return out
