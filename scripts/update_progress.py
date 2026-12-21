import subprocess
import json
import os
from pathlib import Path

# ファイルの場所
status_path = Path("progress/status.json")
readme_path = Path("progress/README.md")
event_path = Path(os.environ["GITHUB_EVENT_PATH"])

# 環境変数
event_name = os.environ.get("EVENT_NAME", "")
ref_name = os.environ.get("REF_NAME", "")
pr_head_ref = os.environ.get("PR_HEAD_REF", "")

# イベント情報を読み込む
event = json.loads(event_path.read_text(encoding="utf-8"))

# 現在の進捗を読み込む
status = json.loads(status_path.read_text(encoding="utf-8"))

print("イベント:", event_name)
print("ブランチ:", ref_name)


# -------------------------
# Pushイベントの判定
# -------------------------

if event_name == "push":

    before = event.get("before", "")
    after = event.get("after", "")

    print("Push前:", before)
    print("Push後:", after)

    # GitHub APIで変更ファイル一覧を取得
    endpoint = None

    if before and not before.startswith("0000000"):
        # 通常のPush：Push前とPush後を比較
        endpoint = (
            f"repos/{os.environ['GITHUB_REPOSITORY']}"
            f"/compare/{before}...{after}"
        )
    else:
        # 新しいブランチへの初回Push
        endpoint = (
            f"repos/{os.environ['GITHUB_REPOSITORY']}"
            f"/commits/{after}"
        )

    result = subprocess.run(
        ["gh", "api", endpoint],
        capture_output=True,
        text=True
    )

    if result.returncode != 0:
        print("GitHub APIエラー:")
        print(result.stderr)
        raise RuntimeError("変更ファイルを取得できませんでした")

    diff_data = json.loads(result.stdout)

    changed_files = [
        file["filename"]
        for file in diff_data.get("files", [])
    ]

    print("検出した変更ファイル:", changed_files)

    # Commit課題
    if any(
        path.startswith("community/members/")
        for path in changed_files
    ):
        status["first_commit"] = True
        print("初めてのCommit: CLEAR")

    # Branch課題
    if ref_name == "feature/add-article":
        status["branch"] = True
        print("Branch: CLEAR")
    


# -------------------------
# Pull Requestイベントの判定
# -------------------------

if event_name == "pull_request":

    print("PRの元ブランチ:", pr_head_ref)

    # 指定ブランチからPRが作られたか確認
    if pr_head_ref == "feature/add-article":
        status["branch"] = True

    # PR作成課題
    status["pull_request"] = True
    print("Pull Request: CLEAR")


# -------------------------
# JSONを保存
# -------------------------

status_path.write_text(
    json.dumps(status, ensure_ascii=False, indent=2) + "\n",
    encoding="utf-8"
)


# -------------------------
# Markdownを生成
# -------------------------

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
    f"## 進捗：{cleared} / {len(tasks)} クリア",
    "",
    "| 課題 | 状態 |",
    "|---|---|",
]

for title, key in tasks:

    if status[key]:
        mark = "✅ CLEAR"
    else:
        mark = "⬜ 未クリア"

    lines.append(f"| {title} | {mark} |")

readme_path.write_text(
    "\n".join(lines) + "\n",
    encoding="utf-8"
)

print("進捗ファイルを更新しました")
