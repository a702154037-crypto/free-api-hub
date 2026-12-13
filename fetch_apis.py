import json
import urllib.request
from datetime import datetime, timezone, timedelta

# 1. 固定收录的主流官方永久免费 API 与知名公益中转站
STATIC_PROVIDERS = [
    {
        "name": "Google AI Studio",
        "type": "官方永久免费",
        "base_url": "https://generativelanguage.googleapis.com/v1beta/openai/",
        "quota": "按项目独立限速（RPM/RPD），无需绑卡",
        "models": ["gemini-3.8-flash", "gemini-3.5-flash", "gemma-4-31b-it"],
        "url": "https://aistudio.google.com/",
        "note": "上下文极大，多模态强；非欧盟区免费层输入可能用于改进模型"
    },
    {
        "name": "Groq",
        "type": "官方永久免费",
        "base_url": "https://api.groq.com/openai/v1",
        "quota": "30 RPM / 1,000 RPD / 20万 Token/天，免绑卡",
        "models": ["openai/gpt-oss-120b", "llama-3.3-70b-versatile", "qwen-qwq-32b"],
        "url": "https://console.groq.com/",
        "note": "推理速度极快，默认不拿免费层数据训练"
    },
    {
        "name": "Cerebras",
        "type": "官方永久免费",
        "base_url": "https://api.cerebras.ai/v1",
        "quota": "每天 100 万 Token（30 RPM），免绑卡",
        "models": ["gpt-oss-120b", "qwen-3-32b", "deepseek-r1-distill-llama-70b"],
        "url": "https://cloud.cerebras.ai/",
        "note": "超高速推理，免费版单次上下文限制约 8K"
    },
    {
        "name": "NVIDIA NIM",
        "type": "官方永久免费",
        "base_url": "https://integrate.api.nvidia.com/v1",
        "quota": "开发者免费接口（40 RPM），免绑卡",
        "models": ["meta/llama-3.3-70b-instruct", "deepseek-ai/deepseek-r1", "qwen/qwen3-235b"],
        "url": "https://build.nvidia.com/",
        "note": "90+ 款开源模型，适合个人测试，禁止商用生产"
    },
    {
        "name": "智谱开放平台 (Z.ai)",
        "type": "官方永久免费",
        "base_url": "https://open.bigmodel.cn/api/paas/v4",
        "quota": "Flash 系列长期免费不限总额",
        "models": ["glm-4.7-flash", "glm-4.5-flash", "glm-4.6v-flash"],
        "url": "https://open.bigmodel.cn/",
        "note": "国内直连免代理，不拿 API 数据训练"
    },
    {
        "name": "ChatAnywhere 公益站",
        "type": "第三方公益/中转",
        "base_url": "https://api.chatanywhere.tech/v1",
        "status_url": "https://api.chatanywhere.tech/v1/models",
        "quota": "免费版每周 50,000 点配额（每日限 100 次请求）",
        "models": ["gpt-4o-mini", "deepseek-chat", "gemini-2.5-flash"],
        "url": "https://github.com/chatanywhere/GPT_API_free",
        "note": "国内直连，需用 GitHub 账号免费领取内测 Key"
    },
    {
        "name": "Sophnet",
        "type": "第三方公益/中转",
        "base_url": "https://www.sophnet.com/api/open-apis/v1",
        "quota": "注册送 100 元额度 + 每日签到送 0.1M Token",
        "models": ["GLM-5.1", "DeepSeek-V4-Pro", "Qwen3-Max"],
        "url": "https://www.sophnet.com/",
        "note": "需手机号注册，适合白嫖国产旗舰模型"
    }
]

def fetch_openrouter_free():
    """自动抓取 OpenRouter 当前所有价格为 0 的免费模型"""
    url = "https://openrouter.ai/api/v1/models"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    free_models = []
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            for m in data.get("data", []):
                pricing = m.get("pricing", {})
                if str(pricing.get("prompt")) == "0" and str(pricing.get("completion")) == "0":
                    free_models.append({
                        "id": m.get("id"),
                        "name": m.get("name"),
                        "context": m.get("context_length", 0)
                    })
    except Exception as e:
        print(f"OpenRouter fetch error: {e}")
    return free_models

def check_status(url):
    """检测中转站/接口当前是否可连通"""
    if not url:
        return "正常"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            return "在线" if resp.status < 500 else "异常"
    except urllib.error.HTTPError as e:
        # 401/403 说明接口存活只是需要鉴权
        return "在线" if e.code in (401, 403) else f"异常({e.code})"
    except Exception:
        return "超时/离线"

def main():
    tz = timezone(timedelta(hours=8))
    now_str = datetime.now(tz).strftime("%Y-%m-%d %H:%M:%S (UTC+8)")

    for p in STATIC_PROVIDERS:
        p["status"] = check_status(p.get("status_url"))

    or_models = fetch_openrouter_free()

    output = {
        "updated_at": now_str,
        "providers": STATIC_PROVIDERS,
        "openrouter_free": {
            "base_url": "https://openrouter.ai/api/v1",
            "quota": "未充值 50 次/天，充值过 $10 享 1,000 次/天（20 RPM）",
            "count": len(or_models),
            "models": or_models
        }
    }

    with open("data.json", "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)
    print(f"更新完成，共抓取 OpenRouter 免费模型 {len(or_models)} 个。")

if __name__ == "__main__":
    main()
