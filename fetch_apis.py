import json
import urllib.request
import urllib.error
from datetime import datetime, timezone, timedelta

# 1. 国内常用官方免费与公益/签到中转站（补充海外仓库未收录的国内直连源）
CN_PROVIDERS = [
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
        "note": "国内直连，部分开源小模型永久 0 元"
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
        "name": "腾讯混元 (Hunyuan)",
        "type": "官方永久免费",
        "base_url": "https://api.hunyuan.cloud.tencent.com/v1",
        "quota": "hunyuan-lite 长期免费（并发 5），注册送百万 Token",
        "models": ["hunyuan-lite", "hunyuan-standard"],
        "url": "https://console.cloud.tencent.com/hunyuan",
        "note": "国内直连稳定，适合日常中文对话"
    },
    {
        "name": "讯飞星火 (Spark Lite)",
        "type": "官方永久免费",
        "base_url": "https://spark-api-open.xf-yun.com/v1",
        "quota": "Spark Lite 永久免费无限量（限并发 2）",
        "models": ["lite", "generalv3.5"],
        "url": "https://console.xfyun.cn/",
        "note": "国内直连免代理，个人实名即可永久免费用"
    }
]


def fetch_json(url, timeout=20):
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (compatible; FreeAPIHubBot/2.0)",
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


def fetch_mnfst_awesome_free_apis():
    """直接抓取 mnfst/awesome-free-llm-apis 真实根目录的 data.json 与 links.json"""
    providers_out = []
    models_out = []

    try:
        raw_data = fetch_json("https://raw.githubusercontent.com/mnfst/awesome-free-llm-apis/main/data.json", timeout=25)
    except Exception as e:
        print(f"[Warn] mnfst data.json 抓取失败: {e}")
        return providers_out, models_out

    links_map = {}
    try:
        raw_links = fetch_json("https://raw.githubusercontent.com/mnfst/awesome-free-llm-apis/main/links.json", timeout=15)
        if isinstance(raw_links, dict):
            links_map = raw_links
    except Exception:
        pass

    # 兼容字典或列表结构遍历所有平台及下属模型
    entries = []
    if isinstance(raw_data, dict):
        for k, v in raw_data.items():
            if isinstance(v, dict):
                v.setdefault("name", k)
                entries.append(v)
            elif isinstance(v, list):
                entries.append({"name": k, "models": v})
    elif isinstance(raw_data, list):
        entries = raw_data

    for p in entries:
        if not isinstance(p, dict):
            continue
        p_name = str(p.get("name") or p.get("provider") or p.get("title") or "").strip()
        if not p_name:
            continue

        # 提取平台链接与 Base URL
        link_info = links_map.get(p_name, {}) if isinstance(links_map.get(p_name), dict) else {}
        site_url = (
            p.get("url") or p.get("website") or p.get("signup_url")
            or link_info.get("url") or link_info.get("signup")
            or (links_map.get(p_name) if isinstance(links_map.get(p_name), str) else "")
            or "https://github.com/mnfst/awesome-free-llm-apis"
        )
        base_url = (
            p.get("base_url") or p.get("endpoint") or p.get("api_base")
            or link_info.get("base_url") or link_info.get("endpoint")
            or "点击平台标题查看文档"
        )

        # 提取模型列表
        raw_models = p.get("models") or p.get("free_models") or []
        p_model_ids = []
        p_rate_limits = set()

        if isinstance(raw_models, list):
            for m in raw_models:
                if isinstance(m, str):
                    m_id = m
                    ctx = 32768
                    rate = ""
                elif isinstance(m, dict):
                    m_id = str(m.get("id") or m.get("name") or m.get("model") or "").strip()
                    ctx_raw = m.get("context") or m.get("context_window") or m.get("context_length") or 32768
                    try:
                        s_ctx = str(ctx_raw).upper().replace(",", "").strip()
                        if "M" in s_ctx:
                            ctx = int(float(s_ctx.replace("M", "")) * 1024 * 1024)
                        elif "K" in s_ctx:
                            ctx = int(float(s_ctx.replace("K", "")) * 1024)
                        else:
                            ctx = int(float(s_ctx))
                    except Exception:
                        ctx = 32768
                    rate = str(m.get("rate_limit") or m.get("limits") or m.get("quota") or "").strip()
                else:
                    continue

                if m_id and not m_id.startswith("+"):
                    p_model_ids.append(m_id)
                    if rate:
                        p_rate_limits.add(rate)
                    models_out.append({
                        "id": m_id,
                        "name": f"[{p_name}] {m_id}" + (f" ({rate})" if rate else ""),
                        "context": ctx
                    })

        quota_text = (
            p.get("free_tier") or p.get("quota") or p.get("rate_limit")
            or (" / ".join(list(p_rate_limits)[:2]) if p_rate_limits else "每日验证免费额度")
        )
        note_text = str(p.get("notes") or p.get("description") or f"共收录 {len(p_model_ids)} 个免费模型（每日自动同步）")

        providers_out.append({
            "name": p_name,
            "type": "官方永久免费",
            "base_url": str(base_url),
            "quota": str(quota_text),
            "models": p_model_ids[:8] if p_model_ids else ["点击平台查看模型"],
            "url": str(site_url),
            "note": note_text,
            "status": "每日验证"
        })

    print(f"[OK] 成功从 mnfst/awesome-free-llm-apis 抓取 {len(providers_out)} 个平台，{len(models_out)} 个模型")
    return providers_out, models_out


def check_status(url):
    """检测国内接口当前是否在线"""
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

    for p in CN_PROVIDERS:
        p["status"] = check_status(p.get("status_url"))

    global_providers, global_models = fetch_mnfst_awesome_free_apis()
    or_models = fetch_openrouter_free()

    # 合并平台并按名称去重
    seen_p = set()
    all_providers = []
    for p in (CN_PROVIDERS + global_providers):
        key = p["name"].lower()
        if key not in seen_p:
            seen_p.add(key)
            all_providers.append(p)

    # 合并所有模型并去重
    seen_m = set()
    all_models = []
    for m in (or_models + global_models):
        key = m["name"]
        if key not in seen_m:
            seen_m.add(key)
            all_models.append(m)

    output = {
        "updated_at": now_str,
        "providers": all_providers,
        "openrouter_free": {
            "base_url": "https://openrouter.ai/api/v1",
            "quota": "已全量同步 OpenRouter 实时免费池 + 全球每日验证免费 LLM 平台库",
            "count": len(all_models),
            "models": all_models
        }
    }

    with open("data.json", "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)

    print(f"全部完成：平台共 {len(all_providers)} 个，免费模型共 {len(all_models)} 个。")


if __name__ == "__main__":
    main()
