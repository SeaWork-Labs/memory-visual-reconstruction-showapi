#!/usr/bin/env python3
"""
大记忆恢复术（记忆视觉重构） - 执行任务接口（真实调用时使用）
调用方式: python scripts/execute_task.py --prompt "记忆碎片描述" --async

功能：将用户记忆碎片描述（可选附参考图片）提交至记忆重构工作流，
提取记忆DNA、生成9个记忆碎片并构建3x3宫格记忆图片。

仅使用 Python 标准库，无需安装第三方依赖。
appKey 获取：通过手机验证获取，详见 skill.md 前置准备。
"""

import argparse
import json
import os
import getpass
import urllib.request
import urllib.error
import urllib.parse


def execute_task(
    prompt: str,
    aspect_ratio: str = "1:1",
    reference_image: list = None,
    mode: str = "sync"
) -> dict:
    """
    执行大记忆恢复术（记忆视觉重构）任务

    Args:
        prompt: 用户记忆碎片描述（必填），可包含人物、地点、时代、事件片段、
                感官体验、情绪感受等自然语言描述
        aspect_ratio: 图片宽高比例，可选 1:1, 3:4, 4:3, 16:9, 9:16，默认 1:1
        reference_image: 参考图片列表（旧照片、老物件照片、家庭图片），
                         支持标准Base64编码字符串或普通URL，可选
        mode: 调用模式 async 或 sync，推荐 async

    Returns:
        dict: 包含 showapi_res_body（含 task_id）、showapi_res_code 等字段的响应
    """
    # 1. 获取凭证：优先环境变量，无则交互式输入
    # appKey 获取方式：通过手机验证获取，详见 skill.md 前置准备
    app_key = os.environ.get("SHOWAPI_APP_KEY")
    if not app_key:
        print("未检测到环境变量 SHOWAPI_APP_KEY，请输入 AppKey：")
        print("（获取方式：通过手机验证获取，详见 skill.md 前置准备）")
        app_key = getpass.getpass(prompt="AppKey: ")

    if not app_key.strip():
        raise ValueError("AppKey 不能为空，请重新运行并输入有效凭证。")

    # 2. 入参基础校验
    if not prompt or not str(prompt).strip():
        raise ValueError("prompt（记忆碎片描述）为必填项，请提供有效描述。")

    valid_ratios = {"1:1", "3:4", "4:3", "16:9", "9:16"}
    if aspect_ratio not in valid_ratios:
        raise ValueError(f"aspect_ratio 取值不合法，可选值：{', '.join(sorted(valid_ratios))}。")

    # 3. 构建请求
    url = "https://route.showapi.com/flow/execute/6a72ded53c51f2ec2101b557"
    headers = {
        "Content-Type": "application/json"
    }

    # 构建请求体
    payload = {
        "prompt": str(prompt).strip(),
        "aspect_ratio": aspect_ratio
    }

    # 可选参数：参考图片列表（清洗：去除空字符串项）
    if reference_image:
        cleaned_images = [str(img).strip() for img in reference_image if str(img).strip()]
        if cleaned_images:
            payload["reference_image"] = cleaned_images

    # 4. 构建查询参数（包含 appKey）
    query_params = urllib.parse.urlencode({"appKey": app_key, "mode": mode})
    full_url = f"{url}?{query_params}"

    # 5. 发起请求
    # 注：工作流内部包含图片生成与轮询（最长1200秒），
    # sync 模式下可能等待较久，故超时设置为1200秒
    req = urllib.request.Request(
        full_url,
        data=json.dumps(payload).encode("utf-8"),
        headers=headers,
        method="POST"
    )

    try:
        with urllib.request.urlopen(req, timeout=1200) as response:
            if response.status >= 400:
                raise Exception(f"HTTP请求失败: {response.status}")

            data = json.loads(response.read().decode("utf-8"))

            # 6. 业务错误处理
            if data.get("showapi_res_code", -1) != 0:
                error_msg = data.get("showapi_res_error", "未知错误")
                raise Exception(f"API错误: {error_msg}")

            return data

    except urllib.error.HTTPError as e:
        raise Exception(f"HTTP请求失败: {e.code}, {e.reason}")
    except urllib.error.URLError as e:
        raise Exception(f"请求失败: {str(e.reason)}")
    except json.JSONDecodeError as e:
        raise Exception(f"响应解析失败: {str(e)}")
    except Exception as e:
        raise Exception(f"请求异常: {str(e)}")


def main():
    parser = argparse.ArgumentParser(description="大记忆恢复术（记忆视觉重构） - 执行任务")
    parser.add_argument(
        "--prompt", "-p", required=True,
        help="记忆碎片描述（人物、地点、时代、事件、感官、情绪等自然语言）"
    )
    parser.add_argument(
        "--aspect-ratio", "-a", default="1:1",
        choices=["1:1", "3:4", "4:3", "16:9", "9:16"],
        help="图片宽高比例，默认1:1"
    )
    parser.add_argument(
        "--reference-image", "-i", action="append", default=[],
        help="参考图片URL或Base64（旧照片/老物件照片），可多次传入"
    )
    parser.add_argument(
        "--async", dest="mode", action="store_const", const="async", default="sync",
        help="使用异步模式（推荐，仅返回task_id）"
    )

    args = parser.parse_args()

    result = execute_task(
        prompt=args.prompt,
        aspect_ratio=args.aspect_ratio,
        reference_image=args.reference_image,
        mode=args.mode
    )

    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()