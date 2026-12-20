
import json
import os
from pathlib import Path

status_path = Path("progress/status.json")
readme_path = Path("progress/README.md")

status = json.loads(status_path.read_text(encoding="utf-8"))

event_name = os.environ.get("EVENT_NAME", "")
ref_name = os.environ.get("REF_NAME", "")
pr_merged = os.environ.get("PR_MERGED", "").lower() == "true"


# Pushされたファイルを確認する
if event_name == "push":
    event_path = Path(os.environ["GITHUB_EVENT_PATH"])
    event = json.loads(event_path.read_text(encoding="utf-8"))

    for commit in event.get("commits", []):
        changed_files = (
            commit.get("added", [])
            + commit.get("modified", [])
            + commit.get("removed", [])
        )

        print("検出した変更ファイル:", changed_files)

        if any(
            path.startswith("community/members/")
            for path in changed_files
        ):
            print("Commit課題をクリアしました")
            status["first_commit"] = True

    # 指定ブランチへのPushを確認
    if ref_name == "feature/add-article":
        status["branch"] = True


# Pull Requestがマージされたことを確認
if event_name == "pull_request" and pr_merged:
    status["pull_request"] = True

# JSONを保存
status_path.write_text(
    json.dumps(status, ensure_ascii=False, indent=2) + "\n",
    encoding="utf-8"
)

# Markdownを生成
tasks = [
    ("初めてのCommit", "first_commit"),
    ("Branch", "branch"),
    ("Pull Request", "pull_request"),
]

cleared = sum(status[key] for _, key in tasks)

lines = [
    "# 学習進捗",
    "",
    "このページはGitHub Actionsによって自動更新されます。",
    "",
    f"**進捗：{cleared} / {len(tasks)} クリア**",
    "",
    "| 課題 | 状態 |",
    "|---|---|",
]

for title, key in tasks:
    mark = "✅ CLEAR" if status[key] else "⬜ 未クリア"
    lines.append(f"| {title} | {mark} |")

readme_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
