"""每日定时任务运行脚本

功能：
1. 运行情绪分析
2. 将完整Markdown报告推送到飞书
3. 将情绪趋势图直接显示在飞书中
"""

import subprocess
import sys
import json
import httpx
from pathlib import Path
from datetime import datetime, timedelta
from typing import Optional
import io
import os

# 强制使用 UTF-8 编码
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

# 配置
PROJECT_DIR = Path(__file__).parent
FEISHU_WEBHOOK = os.environ.get("FEISHU_WEBHOOK", "https://open.feishu.cn/open-apis/bot/v2/hook/1690b295-e029-4752-ba3b-cbd3013ded56")

# 飞书应用凭证（用于上传图片）
FEISHU_APP_ID = os.environ.get("FEISHU_APP_ID", "cli_a92d4c6f20b8dcba")
FEISHU_APP_SECRET = os.environ.get("FEISHU_APP_SECRET", "pLWa0fVSBTK56l3X4m94MbdKfjfjCIKI")

# 飞书消息长度限制（约30KB）
FEISHU_MSG_LIMIT = 30000

# Token缓存
_token_cache = {"token": None, "expire_time": None}


def run_analysis() -> dict:
    """运行情绪分析，返回结果"""
    print(f"[{datetime.now()}] 开始运行情绪分析...")

    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    output_dir = PROJECT_DIR / "output" / "sentiment"
    output_dir.mkdir(parents=True, exist_ok=True)

    cmd = [
        sys.executable, "sentiment_cli.py",
        "--format", "md",
        "--quiet"
    ]

    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"

    try:
        result = subprocess.run(
            cmd,
            cwd=PROJECT_DIR,
            capture_output=True,
            text=True,
            timeout=300,
            encoding='utf-8',
            errors='replace',
            env=env
        )

        if result.returncode != 0:
            print(f"分析失败: {result.stderr}")
            return {"success": False, "error": result.stderr}

        # 查找生成的文件
        reports_dir = output_dir / "reports"
        charts_dir = output_dir / "charts"

        md_files = list(reports_dir.glob("*.md")) if reports_dir.exists() else []
        chart_files = list(charts_dir.glob("*.png")) if charts_dir.exists() else []

        md_file = max(md_files, key=lambda f: f.stat().st_mtime) if md_files else None
        chart_file = max(chart_files, key=lambda f: f.stat().st_mtime) if chart_files else None

        print(f"[{datetime.now()}] 分析完成")
        print(f"  MD: {md_file}")
        print(f"  Chart: {chart_file}")

        return {
            "success": True,
            "md_file": str(md_file) if md_file else None,
            "chart_file": str(chart_file) if chart_file else None
        }

    except subprocess.TimeoutExpired:
        return {"success": False, "error": "分析超时（超过5分钟）"}
    except Exception as e:
        return {"success": False, "error": str(e)}


def load_markdown(md_file: str) -> Optional[str]:
    """加载Markdown报告，移除图片链接（图片单独发送）"""
    try:
        with open(md_file, "r", encoding="utf-8") as f:
            content = f.read()

        # 移除图片链接，避免飞书解析错误
        import re
        # 移除 ![alt](url) 格式的图片链接
        content = re.sub(r'!\[.*?\]\(.*?\)', '', content)
        # 移除可能残留的空行
        content = re.sub(r'\n{3,}', '\n\n', content)

        return content.strip()
    except Exception as e:
        print(f"加载Markdown失败: {e}")
        return None


def split_markdown_for_feishu(md_content: str) -> list:
    """将Markdown内容分割成适合飞书发送的多个部分"""
    if len(md_content) <= FEISHU_MSG_LIMIT:
        return [md_content]

    parts = []
    lines = md_content.split('\n')
    current_part = []
    current_length = 0

    for line in lines:
        if current_length + len(line) + 1 > FEISHU_MSG_LIMIT:
            if current_part:
                parts.append('\n'.join(current_part))
            current_part = [line]
            current_length = len(line) + 1
        else:
            current_part.append(line)
            current_length += len(line) + 1

    if current_part:
        parts.append('\n'.join(current_part))

    return parts


def send_card_to_feishu(md_content: str, title: str, template: str = "blue") -> bool:
    """发送卡片消息到飞书"""
    if len(md_content) > 28000:
        md_content = md_content[:28000] + "\n\n... (内容过长，已截断)"

    message = {
        "msg_type": "interactive",
        "card": {
            "header": {
                "title": {"tag": "plain_text", "content": title},
                "template": template
            },
            "elements": [
                {"tag": "markdown", "content": md_content}
            ]
        }
    }

    try:
        response = httpx.post(FEISHU_WEBHOOK, json=message, timeout=30)
        if response.status_code == 200:
            result = response.json()
            if result.get("code") == 0:
                return True
            else:
                print(f"飞书推送失败: {result}")
        else:
            print(f"飞书推送失败: HTTP {response.status_code}")
    except Exception as e:
        print(f"飞书推送异常: {e}")

    return False


def send_full_report_to_feishu(md_content: str) -> int:
    """发送完整报告到飞书，返回成功发送的消息数"""
    parts = split_markdown_for_feishu(md_content)

    success_count = 0
    total = len(parts)

    for i, part in enumerate(parts):
        if total == 1:
            title = "A股情绪分析报告"
        else:
            title = f"A股情绪分析报告 ({i+1}/{total})"

        if send_card_to_feishu(part, title):
            success_count += 1
            print(f"  已发送第 {i+1}/{total} 部分")
        else:
            print(f"  发送第 {i+1}/{total} 部分失败")

    return success_count


def send_error_notification(error: str) -> bool:
    """发送错误通知"""
    message = {
        "msg_type": "interactive",
        "card": {
            "header": {
                "title": {"tag": "plain_text", "content": "情绪分析运行失败"},
                "template": "red"
            },
            "elements": [
                {"tag": "markdown", "content": f"**错误信息**:\n```\n{error[:2000]}\n```"},
                {"tag": "note", "elements": [
                    {"tag": "plain_text", "content": f"时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"}
                ]}
            ]
        }
    }
    try:
        response = httpx.post(FEISHU_WEBHOOK, json=message, timeout=30)
        return response.status_code == 200 and response.json().get("code") == 0
    except:
        return False


def get_feishu_token() -> Optional[str]:
    """获取飞书 tenant_access_token，带缓存"""
    global _token_cache

    if _token_cache["token"] and _token_cache["expire_time"]:
        if datetime.now() < _token_cache["expire_time"]:
            return _token_cache["token"]

    url = "https://open.feishu.cn/open-apis/auth/v3/tenant_access_token/internal"
    headers = {"Content-Type": "application/json; charset=utf-8"}
    data = {
        "app_id": FEISHU_APP_ID,
        "app_secret": FEISHU_APP_SECRET
    }

    try:
        response = httpx.post(url, headers=headers, json=data, timeout=30)
        result = response.json()

        if result.get("code") == 0:
            token = result["tenant_access_token"]
            expire_seconds = result.get("expire", 7200) - 300
            _token_cache["token"] = token
            _token_cache["expire_time"] = datetime.now() + timedelta(seconds=expire_seconds)
            print(f"  获取飞书Token成功，有效期: {expire_seconds // 60} 分钟")
            return token
        else:
            print(f"获取飞书Token失败: {result}")
            return None
    except Exception as e:
        print(f"获取飞书Token异常: {e}")
        return None


def upload_image_to_feishu(image_path: str) -> Optional[str]:
    """上传图片到飞书并返回 image_key"""
    if not image_path or not Path(image_path).exists():
        print(f"图片文件不存在: {image_path}")
        return None

    try:
        token = get_feishu_token()
        if not token:
            print("无法获取飞书Token，跳过图片上传")
            return None

        with open(image_path, "rb") as f:
            image_data = f.read()

        if len(image_data) > 10 * 1024 * 1024:
            print("图片过大（超过10MB），跳过发送")
            return None

        print(f"  正在上传图片到飞书 ({len(image_data) / 1024:.1f} KB)...")

        url = "https://open.feishu.cn/open-apis/im/v1/images"
        headers = {"Authorization": f"Bearer {token}"}
        files = {
            "image_type": (None, "message"),
            "image": (Path(image_path).name, image_data, "image/png")
        }

        response = httpx.post(url, headers=headers, files=files, timeout=60)
        result = response.json()

        if result.get("code") == 0:
            image_key = result["data"]["image_key"]
            print(f"  图片上传成功，image_key: {image_key}")
            return image_key
        else:
            print(f"  图片上传失败: {result}")
            return None

    except Exception as e:
        print(f"上传图片异常: {e}")
        return None


def send_image_by_key_to_feishu(image_key: str) -> bool:
    """使用 image_key 发送图片消息到飞书"""
    if not image_key:
        return False

    message = {
        "msg_type": "image",
        "content": {
            "image_key": image_key
        }
    }

    try:
        response = httpx.post(FEISHU_WEBHOOK, json=message, timeout=30)
        result = response.json()

        if result.get("code") == 0 or result.get("StatusCode") == 0:
            print(f"  图片消息发送成功！")
            return True
        else:
            print(f"  图片消息发送失败: {result}")
            return False
    except Exception as e:
        print(f"发送图片消息异常: {e}")
        return False


def send_chart_to_feishu(chart_path: str) -> bool:
    """发送图表到飞书"""
    if not chart_path or not Path(chart_path).exists():
        print(f"图表文件不存在: {chart_path}")
        return False

    print(f"  正在处理图表...")
    image_key = upload_image_to_feishu(chart_path)
    if not image_key:
        print("  图表上传失败，无法发送")
        return False

    return send_image_by_key_to_feishu(image_key)


def main():
    """主函数"""
    print("=" * 50)
    print(f"[{datetime.now()}] 开始每日情绪分析任务")
    print("=" * 50)

    result = run_analysis()

    if not result["success"]:
        send_error_notification(result["error"])
        return 1

    # 发送完整Markdown报告
    if result.get("md_file"):
        md_content = load_markdown(result["md_file"])
        if md_content:
            print(f"[{datetime.now()}] 发送完整报告...")
            success_count = send_full_report_to_feishu(md_content)
            print(f"[{datetime.now()}] 完整报告发送完成 ({success_count} 条消息)")

    # 发送图表
    if result.get("chart_file"):
        print(f"[{datetime.now()}] 发送图表...")
        send_chart_to_feishu(result["chart_file"])

    print("=" * 50)
    print(f"[{datetime.now()}] 任务完成")
    print("=" * 50)

    return 0


if __name__ == "__main__":
    sys.exit(main())