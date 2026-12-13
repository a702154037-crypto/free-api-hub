import json
import urllib.request
import urllib.error
from datetime import datetime, timezone, timedelta

# 1. 核心官方永久免费 API 与国内常用公益/签到中转站（保底精选）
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
        "name": "Mistral (La Plateforme)",
        "type": "官方永久免费",
        "base_url": "https://api.mistral.ai/v1",
        "quota": "实验层每月约 10 亿 Token（1 RPS），需验证手机号",
        "models": ["mistral-large-latest", "mistral-small-latest", "codestral-latest"],
        "url": "https://console.mistral.ai/",
        "note": "月度免费总额度极高，控制台可关闭数据训练"
    },
    {
        "name": "NVIDIA NIM",
        "type": "官方永久免费",
        "base_url": "https://integrate.api.nvidia.com/v1",
        "quota": "开发者免费测试接口（40 RPM），免绑卡",
        "models": ["meta/llama-3.3-70b-instruct", "deepseek-ai/deepseek-r1", "qwen/qwen3-235b"],
        "url": "https://build.nvidia.com/",
        "note": "90+ 款开源模型，适合个人测试，禁止商用生产"
    },
    {
        "name": "GitHub Models",
        "type": "官方永久免费",
        "base_url": "https://models.inference.ai.azure.com",
        "quota": "有 GitHub 账号即可免费用，按账号等级限频",
        "models": ["gpt-4o", "gpt-4o-mini", "DeepSeek-R1", "Meta-Llama-3.3-70B-Instruct"],
        "url": "https://github.com/marketplace/models",
        "note": "直接用 GitHub PAT 令牌调用，支持多款闭源与开源模型"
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
        "name": "SiliconFlow (硅基流动)",
        "type": "第三方公益/中转",
        "base_url": "https://api.siliconflow.cn/v1",
        "status_url": "https://api.siliconflow.cn/v1/models",
        "quota": "注册送 14 元额度 + 多款 7B/8B/9B 小模型永久免费",
        "models": ["Qwen/Qwen2.5-7B-Instruct", "THUDM/glm-4-9b-chat", "deepseek-ai/DeepSeek-R1-Distill-Qwen-7B"],
        "url": "https://cloud.siliconflow.cn/",
        "note": "国内直连，部分开源小模型标注免费（0元/百万Token）"
    },
    {
        "name": "ChatAnywhere 公益站",
        "type": "第三方公益/中转",
        "base_url": "https://api.chatanywhere.tech/v1",
        "status_url": "https://api.chatanywhere.tech/v1/models",
        "quota": "免费版每周 50,000 点配额（每日限 100 次请求）",
        "models": ["gpt-4o-mini", "deepseek-chat", "gemini-2.5-flash"],
        "url": "https://github.com/chatanywhere/GPT_API_free",
        "note": "老牌国内直连公益站，需用 GitHub 账号免费领 Key"
    },
    {
        "name": "Sophnet",
        "type": "第三方公益/中转",
        "base_url": "https://www.sophnet.com/api/open-apis/v1",
        "quota": "注册送 100 元额度 + 每日签到送 0.1M Token",
        "models": ["GLM-5.1", "DeepSeek-V4-Pro", "Qwen3-Max"],
        "url": "https://www.sophnet.com/",
        "note": "需手机号注册，适合白嫖国产旗舰模型"
    },
    {
        "name": "AirForce 公益接口",
        "type": "第三方公益/中转",
        "base_url": "https://api.airforce/v1",
        "status_url": "https://api.airforce/v1/models",
        "quota": "Google/GitHub 登录，每天免费 1,000 次请求（1 RPM）",
        "models": ["glm-5", "deepseek-v3", "gpt-4o-mini"],
        "url": "https://api.airforce/",
        "note": "海外免费聚合接口，适合低频测试"
    }
]


def fetch_json(url, timeout=18):
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (compatible; FreeAPIHubBot/1.0)",
            "Accept": "application/json"
        }
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_openrouter_free():
    """抓取 OpenRouter 实时所有 0 费用模型"""
    results = []
    try:
        data = fetch_json("https://openrouter.ai/api/v1/models", timeout=20)
        for m in data.get("data", []):
            pricing = m.get("pricing", {})
            if str(pricing.get("prompt")) == "0" and str(pricing.get("completion")) == "0":
                m_id = m.get("id", "")
                results.append({
                    "id": m_id,
                    "name": f"[OpenRouter] {m.get('name', m_id)}",
                    "context": int(m.get("context_length") or 32768)
                })
    except Exception as e:
        print(f"[Warn] OpenRouter 抓取失败: {e}")
    return results


def fetch_nejib1_freellm():
    """同步开源仓库 nejib1/Free-LLM 每日验证的全网 80+ 平台免费模型清单"""
    results = []
    candidate_urls = [
        "https://raw.githubusercontent.com/nejib1/Free-LLM/main/data/models.json",
        "https://raw.githubusercontent.com/nejib1/Free-LLM/main/models.json",
        "https://raw.githubusercontent.com/nejib1/Free-LLM/main/data/free_models.json"
    ]
    for url in candidate_urls:
        try:
            data = fetch_json(url, timeout=18)
            items = data if isinstance(data, list) else (
                data.get("models") or data.get("data") or []
            )
            if not items:
                continue
            for item in items:
                if not isinstance(item, dict):
                    continue
                m_id = item.get("model_id") or item.get("id") or item.get("model") or item.get("name")
                provider = item.get("provider") or item.get("platform") or item.get("source") or "Free-LLM库"
                ctx = item.get("context_window") or item.get("context_length") or item.get("context") or 32768
                try:
                    ctx_num = int(float(str(ctx).replace("k", "000").replace("K", "000")))
                except Exception:
                    ctx_num = 32768
                if m_id:
                    results.append({
                        "id": str(m_id),
                        "name": f"[{provider}] {m_id}",
                        "context": ctx_num
                    })
            if results:
                print(f"[OK] 成功从 {url} 同步 {len(results)} 条模型数据")
                break
        except Exception:
            continue
    return results


def fetch_awesome_freellm_providers():
    """同步开源仓库 open-free-llm-api 的全网免费平台目录并合并进上方平台卡片"""
    extra_providers = []
    candidate_urls = [
        "https://raw.githubusercontent.com/open-free-llm-api/awesome-freellm-apis/main/data/providers.json",
        "https://raw.githubusercontent.com/open-free-llm-api/awesome-freellm-apis/main/providers.json"
    ]
    existing_names = {p["name"].lower() for p in STATIC_PROVIDERS}

    for url in candidate_urls:
        try:
            data = fetch_json(url, timeout=18)
            items = data if isinstance(data, list) else (
                data.get("providers") or data.get("apis") or []
            )
            for item in items:
                if not isinstance(item, dict):
                    continue
                name = str(item.get("name") or item.get("provider") or "").strip()
                if not name or any(name.lower() in ex or ex in name.lower() for ex in existing_names):
                    continue
                base_url = item.get("base_url") or item.get("endpoint") or item.get("api_base") or "见官网文档"
                quota = item.get("free_tier") or item.get("quota") or item.get("rate_limit") or "社区收录免费层"
                models = item.get("models") or item.get("free_models") or ["查看官网可用模型"]
                if isinstance(models, list):
                    models = [str(x.get("id") if isinstance(x, dict) else x) for x in models[:6]]
                site_url = item.get("url") or item.get("website") or item.get("docs") or "https://github.com/open-free-llm-api/awesome-freellm-apis"
                note = item.get("notes") or item.get("description") or "来自开源社区每日监控清单"

                extra_providers.append({
                    "name": name,
                    "type": "官方永久免费",
                    "base_url": str(base_url),
                    "quota": str(quota),
                    "models": models,
                    "url": str(site_url),
                    "note": str(note),
                    "status": "社区收录"
                })
                existing_names.add(name.lower())
            if extra_providers:
                print(f"[OK] 成功同步 {len(extra_providers)} 个社区免费平台")
                break
        except Exception:
            continue
    return extra_providers


def check_status(url):
    """检测接口当前是否存活"""
    if not url:
        return "正常"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            return "在线" if resp.status < 500 else "异常"
    except urllib.error.HTTPError as e:
        return "在线" if e.code in (401, 403) else f"异常({e.code})"
    except Exception:
        return "超时/离线"


def main():
    tz = timezone(timedelta(hours=8))
    now_str = datetime.now(tz).strftime("%Y-%m-%d %H:%M:%S (UTC+8)")

    # 1. 检测本地精选平台连通性
    for p in STATIC_PROVIDERS:
        p["status"] = check_status(p.get("status_url"))

    # 2. 合并社区同步的新增平台
    community_providers = fetch_awesome_freellm_providers()
    all_providers = STATIC_PROVIDERS + community_providers

    # 3. 抓取 OpenRouter + 开源社区每日验证模型池并去重
    or_models = fetch_openrouter_free()
    nejib_models = fetch_nejib1_freellm()

    seen = set()
    merged_models = []
    for m in (or_models + nejib_models):
        key = m["name"]
        if key not in seen:
            seen.add(key)
            merged_models.append(m)

    output = {
        "updated_at": now_str,
        "providers": all_providers,
        "openrouter_free": {
            "base_url": "https://openrouter.ai/api/v1",
            "quota": "已自动聚合 OpenRouter 实时免费池 + GitHub 每日验证全网免费模型库",
            "count": len(merged_models),
            "models": merged_models
        }
    }

    with open("data.json", "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)

    print(f"全部完成：平台共 {len(all_providers)} 个，免费模型共 {len(merged_models)} 个。")


if __name__ == "__main__":
    main()
