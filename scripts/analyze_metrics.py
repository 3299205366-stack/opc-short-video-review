#!/usr/bin/env python3
"""Summarize short-video CSV metrics for script and content iteration."""

from __future__ import annotations

import argparse
import csv
import io
import json
import math
import re
import sys
from dataclasses import dataclass
from typing import Iterable


ALIASES = {
    "title": ["title", "caption", "video", "name", "标题", "视频标题", "文案", "作品"],
    "views": ["views", "plays", "play_count", "video_views", "播放", "播放量", "观看", "观看量"],
    "impressions": ["impressions", "reach", "曝光", "曝光量", "展现", "展现量", "推荐量"],
    "duration": ["duration", "length", "video_duration", "时长", "视频时长"],
    "avg_watch_time": ["avg_watch_time", "average_watch_time", "avg_view_duration", "平均观看时长", "平均播放时长"],
    "completion_rate": ["completion_rate", "finish_rate", "full_watch_rate", "完播率", "播放完成率", "看完率"],
    "retention_3s": ["3s_retention", "retention_3s", "3秒留存", "3s留存", "三秒留存"],
    "retention_5s": ["5s_retention", "retention_5s", "5秒留存", "5s留存", "五秒留存"],
    "likes": ["likes", "like_count", "点赞", "点赞量"],
    "comments": ["comments", "comment_count", "评论", "评论量"],
    "shares": ["shares", "share_count", "分享", "分享量", "转发", "转发量"],
    "saves": ["saves", "favorites", "collects", "收藏", "收藏量"],
    "follows": ["follows", "followers", "new_followers", "涨粉", "新增粉丝", "关注"],
    "profile_clicks": ["profile_clicks", "profile_visits", "主页访问", "主页点击", "个人页访问"],
    "link_clicks": ["link_clicks", "clicks", "商品点击", "链接点击", "按钮点击", "点击"],
    "conversions": ["conversions", "orders", "leads", "转化", "成交", "订单", "线索"],
    "publish_time": ["publish_time", "published_at", "date", "发布时间", "发布日期", "时间"],
}

RATE_FIELDS = {"completion_rate", "retention_3s", "retention_5s"}
TIME_FIELDS = {"duration", "avg_watch_time"}


@dataclass
class VideoRow:
    source_index: int
    values: dict[str, float | str | None]
    derived: dict[str, float | None]


def normalize_header(value: str) -> str:
    return re.sub(r"[\s_\-()/（）:：%]+", "", value.strip().lower())


def build_header_map(headers: Iterable[str]) -> dict[str, str]:
    normalized = {normalize_header(header): header for header in headers}
    result = {}
    for field, aliases in ALIASES.items():
        for alias in aliases:
            key = normalize_header(alias)
            if key in normalized:
                result[field] = normalized[key]
                break
    return result


def parse_number(value: str | None, *, is_rate: bool = False, is_time: bool = False) -> float | None:
    if value is None:
        return None
    text = str(value).strip()
    if not text or text in {"-", "--", "N/A", "n/a", "None", "null"}:
        return None

    if is_time and ":" in text:
        parts = [part.strip() for part in text.split(":")]
        if all(re.match(r"^\d+(?:\.\d+)?$", part) for part in parts):
            seconds = 0.0
            for part in parts:
                seconds = seconds * 60 + float(part)
            return seconds

    multiplier = 1.0
    if "%" in text:
        is_rate = True
    if "亿" in text:
        multiplier = 100_000_000.0
    elif "万" in text:
        multiplier = 10_000.0
    elif re.search(r"[kK]\b", text):
        multiplier = 1_000.0
    elif re.search(r"[mM]\b", text):
        multiplier = 1_000_000.0

    cleaned = re.sub(r"[,，%％+\s]", "", text)
    cleaned = re.sub(r"[万亿kKmM]", "", cleaned)
    match = re.search(r"-?\d+(?:\.\d+)?", cleaned)
    if not match:
        return None

    number = float(match.group(0)) * multiplier
    if is_rate and number > 1:
        number = number / 100.0
    return number


def safe_divide(numerator: float | None, denominator: float | None) -> float | None:
    if numerator is None or denominator in (None, 0):
        return None
    return numerator / denominator


def pct(value: float | None) -> str:
    if value is None or math.isnan(value):
        return "-"
    return f"{value * 100:.2f}%"


def compact(value: float | None) -> str:
    if value is None or math.isnan(value):
        return "-"
    if abs(value) >= 100_000_000:
        return f"{value / 100_000_000:.2f}亿"
    if abs(value) >= 10_000:
        return f"{value / 10_000:.2f}万"
    if abs(value) >= 1000:
        return f"{value:,.0f}"
    if value == int(value):
        return str(int(value))
    return f"{value:.2f}"


def open_csv_handle(path: str) -> io.StringIO:
    if path == "-":
        return io.StringIO(sys.stdin.read())

    last_error: Exception | None = None
    for encoding in ("utf-8-sig", "utf-8", "gbk", "gb18030"):
        try:
            with open(path, "r", encoding=encoding, newline="") as file:
                return io.StringIO(file.read())
        except UnicodeDecodeError as error:
            last_error = error
            continue
        except FileNotFoundError:
            raise SystemExit(f"File not found: {path}")
    raise SystemExit(f"Could not decode CSV as utf-8/gbk: {last_error}")


def read_rows(path: str) -> tuple[list[VideoRow], list[str], dict[str, str]]:
    handle = open_csv_handle(path)
    try:
        reader = csv.DictReader(handle)
        if not reader.fieldnames:
            return [], [], {}
        header_map = build_header_map(reader.fieldnames)
        rows: list[VideoRow] = []
        for idx, raw in enumerate(reader, start=1):
            values: dict[str, float | str | None] = {}
            for field, source_header in header_map.items():
                raw_value = raw.get(source_header)
                if field in {"title", "publish_time"}:
                    values[field] = raw_value.strip() if isinstance(raw_value, str) else raw_value
                else:
                    values[field] = parse_number(
                        raw_value,
                        is_rate=field in RATE_FIELDS,
                        is_time=field in TIME_FIELDS,
                    )

            views = values.get("views")
            duration = values.get("duration")
            avg_watch_time = values.get("avg_watch_time")
            likes = values.get("likes")
            comments = values.get("comments")
            shares = values.get("shares")
            saves = values.get("saves")
            follows = values.get("follows")
            profile_clicks = values.get("profile_clicks")
            link_clicks = values.get("link_clicks")
            conversions = values.get("conversions")

            engagement = None
            if isinstance(views, float) and views:
                total_engagement = sum(
                    value for value in [likes, comments, shares, saves] if isinstance(value, float)
                )
                engagement = total_engagement / views

            derived = {
                "avg_watch_pct": safe_divide(
                    avg_watch_time if isinstance(avg_watch_time, float) else None,
                    duration if isinstance(duration, float) else None,
                ),
                "engagement_rate": engagement,
                "like_rate": safe_divide(likes if isinstance(likes, float) else None, views if isinstance(views, float) else None),
                "comment_rate": safe_divide(comments if isinstance(comments, float) else None, views if isinstance(views, float) else None),
                "share_rate": safe_divide(shares if isinstance(shares, float) else None, views if isinstance(views, float) else None),
                "save_rate": safe_divide(saves if isinstance(saves, float) else None, views if isinstance(views, float) else None),
                "follow_rate": safe_divide(follows if isinstance(follows, float) else None, views if isinstance(views, float) else None),
                "profile_click_rate": safe_divide(profile_clicks if isinstance(profile_clicks, float) else None, views if isinstance(views, float) else None),
                "link_click_rate": safe_divide(link_clicks if isinstance(link_clicks, float) else None, views if isinstance(views, float) else None),
                "conversion_rate": safe_divide(conversions if isinstance(conversions, float) else None, views if isinstance(views, float) else None),
            }
            rows.append(VideoRow(idx, values, derived))
        return rows, list(reader.fieldnames or []), header_map
    finally:
        handle.close()


def median(values: Iterable[float | None]) -> float | None:
    numbers = sorted(value for value in values if isinstance(value, float) and not math.isnan(value))
    if not numbers:
        return None
    middle = len(numbers) // 2
    if len(numbers) % 2:
        return numbers[middle]
    return (numbers[middle - 1] + numbers[middle]) / 2.0


def best_by(rows: list[VideoRow], key: str, derived: bool = False) -> VideoRow | None:
    def get(row: VideoRow) -> float:
        source = row.derived if derived else row.values
        value = source.get(key)
        return value if isinstance(value, float) else float("-inf")

    candidates = [row for row in rows if get(row) != float("-inf")]
    return max(candidates, key=get) if candidates else None


def row_label(row: VideoRow) -> str:
    title = row.values.get("title")
    if isinstance(title, str) and title:
        return title[:60]
    return f"row {row.source_index}"


def metric_value(row: VideoRow, key: str) -> float | None:
    value = row.values.get(key)
    if isinstance(value, float):
        return value
    value = row.derived.get(key)
    if isinstance(value, float):
        return value
    return None


def baseline_medians(rows: list[VideoRow]) -> dict[str, float | None]:
    keys = [
        "views",
        "impressions",
        "completion_rate",
        "retention_3s",
        "retention_5s",
        "avg_watch_pct",
        "engagement_rate",
        "like_rate",
        "comment_rate",
        "share_rate",
        "save_rate",
        "follow_rate",
        "profile_click_rate",
        "link_click_rate",
        "conversion_rate",
    ]
    return {key: median(metric_value(row, key) for row in rows) for key in keys}


def relative(row: VideoRow, baselines: dict[str, float | None], key: str) -> float | None:
    current = metric_value(row, key)
    baseline = baselines.get(key)
    if current is None or baseline in (None, 0):
        return None
    return current / baseline


def diagnostic_signals(row: VideoRow, baselines: dict[str, float | None], row_count: int) -> list[str]:
    signals: list[str] = []
    if row_count < 2:
        signals.append("Only one row: use this as a hypothesis, not an account-level rule.")

    retention = metric_value(row, "retention_3s") or metric_value(row, "retention_5s")
    completion_rel = relative(row, baselines, "completion_rate")
    watch_rel = relative(row, baselines, "avg_watch_pct")
    engagement_rel = relative(row, baselines, "engagement_rate")
    like_rel = relative(row, baselines, "like_rate")
    comment_rel = relative(row, baselines, "comment_rate")
    share_rel = relative(row, baselines, "share_rate")
    save_rel = relative(row, baselines, "save_rate")
    follow_rel = relative(row, baselines, "follow_rate")
    conversion_rel = relative(row, baselines, "conversion_rate")

    if retention is not None and retention < 0.65:
        signals.append("Early retention looks weak: check hook, first sentence, and cover/title promise match.")
    if completion_rel is not None and completion_rel < 0.8:
        signals.append("Completion is below batch median: check pacing, filler, delayed payoff, or video length.")
    if watch_rel is not None and watch_rel < 0.8:
        signals.append("Average watch percent is below batch median: look for mid-video drop or low value density.")
    if engagement_rel is not None and completion_rel is not None and completion_rel >= 0.95 and engagement_rel < 0.75:
        signals.append("Retention is acceptable but engagement is weak: add stronger emotion, stance, or save/share utility.")
    if like_rel is not None and like_rel < 0.65:
        signals.append("Like rate is weak: check emotional payoff, stance, and whether the viewer feels represented.")
    if comment_rel is not None and comment_rel < 0.65:
        signals.append("Comment rate is weak: add a real choice, debate, confession, or audience-specific question.")
    if share_rel is not None and share_rel >= 1.3:
        signals.append("Share rate is strong: preserve the social/emotional trigger behind this script.")
    if save_rel is not None and save_rel >= 1.3:
        signals.append("Save rate is strong: preserve the checklist/template/proof value and consider moving it earlier.")
    if follow_rel is not None and engagement_rel is not None and engagement_rel >= 1.15 and follow_rel < 0.75:
        signals.append("Engagement beats baseline but follow rate lags: strengthen creator identity and series promise.")
    if conversion_rel is not None and engagement_rel is not None and engagement_rel >= 1.15 and conversion_rel < 0.75:
        signals.append("Engagement does not convert: align CTA and offer with the video's promise.")
    if not signals:
        signals.append("No obvious metric anomaly: compare script, cover/title, traffic source, and external timing before changing strategy.")
    return signals


def to_payload(rows: list[VideoRow], headers: list[str], header_map: dict[str, str]) -> dict:
    present = sorted(header_map.keys())
    missing_core = [
        field
        for field in ["views", "duration", "avg_watch_time", "completion_rate", "likes", "comments", "shares", "saves"]
        if field not in header_map
    ]
    baselines = baseline_medians(rows)
    summaries = []
    for row in rows:
        values = row.values
        derived = row.derived
        summaries.append(
            {
                "row": row.source_index,
                "title": row_label(row),
                "views": values.get("views"),
                "completion_rate": values.get("completion_rate"),
                "retention_3s": values.get("retention_3s"),
                "retention_5s": values.get("retention_5s"),
                "avg_watch_pct": derived.get("avg_watch_pct"),
                "engagement_rate": derived.get("engagement_rate"),
                "like_rate": derived.get("like_rate"),
                "comment_rate": derived.get("comment_rate"),
                "share_rate": derived.get("share_rate"),
                "save_rate": derived.get("save_rate"),
                "follow_rate": derived.get("follow_rate"),
                "profile_click_rate": derived.get("profile_click_rate"),
                "link_click_rate": derived.get("link_click_rate"),
                "conversion_rate": derived.get("conversion_rate"),
                "signals": diagnostic_signals(row, baselines, len(rows)),
            }
        )
    leaders = {}
    for key, derived in [
        ("views", False),
        ("completion_rate", False),
        ("retention_3s", False),
        ("retention_5s", False),
        ("avg_watch_pct", True),
        ("engagement_rate", True),
        ("like_rate", True),
        ("comment_rate", True),
        ("share_rate", True),
        ("save_rate", True),
        ("follow_rate", True),
        ("conversion_rate", True),
    ]:
        row = best_by(rows, key, derived)
        if row:
            source = row.derived if derived else row.values
            leaders[key] = {"row": row.source_index, "title": row_label(row), "value": source.get(key)}
    return {
        "row_count": len(rows),
        "detected_columns": present,
        "missing_core_columns": missing_core,
        "source_headers": headers,
        "baseline_median": {key: value for key, value in baselines.items() if value is not None},
        "leaders": leaders,
        "rows": summaries,
    }


def render_markdown(payload: dict, top_n: int) -> str:
    lines = []
    lines.append("# Short-Video Metrics Summary")
    lines.append("")
    lines.append(f"- Rows analyzed: {payload['row_count']}")
    lines.append(f"- Detected fields: {', '.join(payload['detected_columns']) or 'none'}")
    missing = ", ".join(payload["missing_core_columns"]) or "none"
    lines.append(f"- Missing core fields: {missing}")
    if payload["row_count"] < 2:
        lines.append("- Baseline: only one row, so diagnostic signals are hypotheses.")
    lines.append("")

    if payload["leaders"]:
        lines.append("## Leaders")
        for key, item in payload["leaders"].items():
            value = item["value"]
            rendered = pct(value) if "rate" in key or "pct" in key or key in {"retention_3s", "retention_5s"} else compact(value)
            lines.append(f"- {key}: {rendered} - {item['title']} (row {item['row']})")
        lines.append("")

    if payload["baseline_median"]:
        lines.append("## Batch Median Baseline")
        for key, value in payload["baseline_median"].items():
            rendered = pct(value) if "rate" in key or "pct" in key or key.startswith("retention") else compact(value)
            lines.append(f"- {key}: {rendered}")
        lines.append("")

    rows = payload["rows"][:top_n]
    if rows:
        lines.append("## Rows")
        lines.append("| Row | Title | Views | Completion | Avg Watch % | Engagement | Like | Comment | Share | Save | Follow |")
        lines.append("| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
        for row in rows:
            lines.append(
                "| {row} | {title} | {views} | {completion} | {avg_watch} | {engagement} | {like} | {comment} | {share} | {save} | {follow} |".format(
                    row=row["row"],
                    title=str(row["title"]).replace("|", "/"),
                    views=compact(row["views"]),
                    completion=pct(row["completion_rate"]),
                    avg_watch=pct(row["avg_watch_pct"]),
                    engagement=pct(row["engagement_rate"]),
                    like=pct(row["like_rate"]),
                    comment=pct(row["comment_rate"]),
                    share=pct(row["share_rate"]),
                    save=pct(row["save_rate"]),
                    follow=pct(row["follow_rate"]),
                )
            )
        lines.append("")

    if rows:
        lines.append("## Initial Signals")
        for row in rows:
            lines.append(f"- Row {row['row']} - {row['title']}")
            for signal in row.get("signals", []):
                lines.append(f"  - {signal}")
        lines.append("")

    lines.append("## Notes")
    lines.append("- Use this summary as metric normalization; still connect the pattern back to script, hook, cover, audience, and platform context.")
    lines.append("- If completion or retention columns are missing, ask for the platform retention chart or average watch time before making strong retention claims.")
    return "\n".join(lines)


def self_test() -> int:
    sample = """标题,播放量,视频时长,平均观看时长,完播率,点赞量,评论量,分享量,收藏量,涨粉
Mistake hook,12000,0:38,0:19,31%,660,90,80,120,55
Story hook,8000,0:42,0:28,44%,700,160,140,210,120
Generic tips,3000,35,9,16%,80,8,4,20,6
"""
    original_stdin = sys.stdin
    sys.stdin = io.StringIO(sample)
    try:
        rows, headers, header_map = read_rows("-")
        payload = to_payload(rows, headers, header_map)
        assert payload["row_count"] == 3
        assert "views" in payload["detected_columns"]
        assert payload["leaders"]["engagement_rate"]["row"] == 2
        print(render_markdown(payload, top_n=5))
    finally:
        sys.stdin = original_stdin
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Summarize short-video CSV metrics.")
    parser.add_argument("csv_path", nargs="?", help="Path to CSV export, or '-' for stdin.")
    parser.add_argument("--format", choices=["markdown", "json"], default="markdown")
    parser.add_argument("--json", action="store_true", help="Shortcut for --format json.")
    parser.add_argument("--top", type=int, default=20, help="Rows to include in markdown table.")
    parser.add_argument("--self-test", action="store_true", help="Run an embedded smoke test.")
    args = parser.parse_args()

    if args.self_test:
        return self_test()
    if not args.csv_path:
        parser.error("csv_path is required unless --self-test is used")

    rows, headers, header_map = read_rows(args.csv_path)
    payload = to_payload(rows, headers, header_map)
    if args.json or args.format == "json":
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print(render_markdown(payload, top_n=args.top))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
