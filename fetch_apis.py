import json
import urllib.request
import urllib.error
from datetime import datetime, timezone, timedelta

# 全网主流官方永久免费 API + 海外高速推理站 + 国内直连免费/公益中转站（26 个精选活跃源）
ALL_PROVIDERS = [
    # --- 海外官方永久免费 / 开发者免费层 ---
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
        "note": "LPU 极速推理，默认不拿免费层数据训练"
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
        "name": "SambaNova Cloud",
        "type": "官方永久免费",
        "base_url": "https://api.sambanova.ai/v1",
        "quota": "开发者免费层（约 20~30 RPM），免绑卡注册即送额度",
        "models": ["DeepSeek-R1", "DeepSeek-V3-0324", "Meta-Llama-3.3-70B-Instruct", "QwQ-32B"],
        "url": "https://cloud.sambanova.ai/",
        "note": "主打满血版 DeepSeek 与 Llama 极速推理"
    },
    {
        "name": "Mistral (La Plateforme)",
        "type": "官方永久免费",
        "base_url": "https://api.mistral.ai/v1",
        "quota": "实验层每月约 10 亿 Token（1 RPS），需验证手机号",
        "models": ["mistral-large-latest", "mistral-small-latest", "codestral-latest"],
        "url": "https://console.mistral.ai/",
        "note": "月度免费总额极高，控制台可关闭数据训练"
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
        "name": "Cohere",
        "type": "官方永久免费",
        "base_url": "https://api.cohere.ai/compatibility/v1",
        "quota": "Trial 免费 Key（20 RPM / 1,000 次/月），免绑卡",
        "models": ["command-a-03-2025", "command-r-plus-08-2024", "command-r7b-12-2024"],
        "url": "https://dashboard.cohere.com/",
        "note": "RAG 与长文总结能力强，支持 OpenAI 兼容端点"
    },
    {
        "name": "Cloudflare Workers AI",
        "type": "官方永久免费",
        "base_url": "https://api.cloudflare.com/client/v4/accounts/你的账户ID/ai/v1",
        "quota": "每天 10,000 Neurons 免费算力，每日 UTC 0点重置",
        "models": ["@cf/meta/llama-3.3-70b-instruct-fp8-fast", "@cf/qwen/qwq-32b", "@cf/deepseek-ai/deepseek-r1-distill-qwen-32b"],
        "url": "https://dash.cloudflare.com/",
        "note": "无需绑卡，适合边缘轻量调用（需替换 URL 中的账户 ID）"
    },
    {
        "name": "HuggingFace Inference",
        "type": "官方永久免费",
        "base_url": "https://router.huggingface.co/v1",
        "quota": "免费账号每月含一定额度 Serverless 推理调用",
        "models": ["Qwen/Qwen2.5-72B-Instruct", "meta-llama/Llama-3.3-70B-Instruct", "deepseek-ai/DeepSeek-R1"],
        "url": "https://huggingface.co/settings/tokens",
        "note": "一个 HF Token 即可调用平台托管的上百款开源模型"
    },
    {
        "name": "Together AI (注册赠金)",
        "type": "官方永久免费",
        "base_url": "https://api.together.xyz/v1",
        "quota": "新账号注册送 $1 ~ $5 试用额度 + 少量免费测试模型",
        "models": ["meta-llama/Llama-3.3-70B-Instruct-Turbo-Free", "deepseek-ai/DeepSeek-R1-Distill-Llama-70B-free"],
        "url": "https://api.together.xyz/",
        "note": "带 -free 后缀的模型可直接免费低并发调用"
    },
    {
        "name": "Fireworks AI (注册赠金)",
        "type": "官方永久免费",
        "base_url": "https://api.fireworks.ai/inference/v1",
        "quota": "新账号注册送 $1 免费试用额度，无需绑卡",
        "models": ["accounts/fireworks/models/deepseek-r1", "accounts/fireworks/models/llama-v3p3-70b-instruct"],
        "url": "https://fireworks.ai/",
        "note": "推理速度极快，适合体验满血开源旗舰"
    },
    {
        "name": "Kilo AI Gateway",
        "type": "官方永久免费",
        "base_url": "https://api.kilocode.ai/api/openrouter/",
        "quota": "提供多款限时免费编程与对话模型，无需绑卡",
        "models": ["kilo/auto-free", "deepseek/deepseek-chat-free"],
        "url": "https://kilocode.ai/",
        "note": "兼容 OpenAI 格式，适合接入编程助手与客户端"
    },

    # --- 国内直连官方免费平台（免代理） ---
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
        "name": "魔搭社区 (ModelScope)",
        "type": "官方永久免费",
        "base_url": "https://api-inference.modelscope.cn/v1/",
        "quota": "绑定阿里云账号每天免费 2,000 次 API 推理调用",
        "models": ["Qwen/Qwen3-235B-A22B", "deepseek-ai/DeepSeek-R1", "deepseek-ai/DeepSeek-V3"],
        "url": "https://modelscope.cn/my/myaccesstoken",
        "note": "国内直连宝藏平台，可免费调用满血 DeepSeek 与 Qwen"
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
    },
    {
        "name": "百度千帆 (Qianfan)",
        "type": "官方永久免费",
        "base_url": "https://qianfan.baidubce.com/v2",
        "quota": "ERNIE-Speed / ERNIE-Lite 系列长期免费调用",
        "models": ["ernie-speed-128k", "ernie-lite-8k", "deepseek-r1"],
        "url": "https://console.bce.baidu.com/qianfan/",
        "note": "国内直连，需在控制台创建 API Key"
    },
    {
        "name": "阿里百炼 (DashScope)",
        "type": "官方永久免费",
        "base_url": "https://dashscope.aliyuncs.com/compatible-mode/v1",
        "quota": "新用户开通即送每款模型 100 万免费 Token（有效期半年）",
        "models": ["qwen-max", "qwen-plus", "qwen-turbo", "deepseek-r1"],
        "url": "https://bailian.console.aliyun.com/",
        "note": "国内直连，支持全系通义千问及第三方托管模型"
    },
    {
        "name": "字节火山方舟 (Ark)",
        "type": "官方永久免费",
        "base_url": "https://ark.cn-beijing.volces.com/api/v3",
        "quota": "每个推理接入点送 50 万免费 Token 额度",
        "models": ["doubao-1-5-pro-32k", "deepseek-r1-250120", "deepseek-v3-241226"],
        "url": "https://console.volcengine.com/ark",
        "note": "国内直连速度极快，需在控制台创建推理接入点 ID"
    },

    # --- 第三方公益站 / 注册赠额中转站 ---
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
        "name": "AirForce 公益接口",
        "type": "第三方公益/中转",
        "base_url": "https://api.airforce/v1",
        "status_url": "https://api.airforce/v1/models",
        "quota": "Google/GitHub 登录，每天免费 1,000 次请求（1 RPM）",
        "models": ["glm-5", "deepseek-v3", "gpt-4o-mini"],
        "url": "https://api.airforce/",
        "note": "海外免费聚合接口，适合低频测试"
    },
    {
        "name": "Pollinations.AI (免Key直连)",
        "type": "第三方公益/中转",
        "base_url": "https://text.pollinations.ai/openai",
        "status_url": "https://text.pollinations.ai/models",
        "quota": "完全免注册、免 API Key 直接调用（限低并发）",
        "models": ["openai", "mistral", "deepseek", "qwen-coder"],
        "url": "https://pollinations.ai/",
        "note": "无需申请 Key，随便填个字符串就能直接跑通的公益接口"
    },
    {
        "name": "DuckDuckGo AI 公益代理",
        "type": "第三方公益/中转",
        "base_url": "https://api.duckduckgo.com/v1",
        "quota": "免费免注册匿名调用（需配合开源反代或聚合站使用）",
        "models": ["gpt-4o-mini", "claude-3-haiku", "llama-3.3-70b"],
        "url": "https://duckduckgo.com/?q=DuckDuckGo+AI+Chat&ia=chat",
        "note": "隐私匿名免费入口，适合轻量日常问答"
    }
]


def check_status(url):
    """检测中转站/接口当前是否在线"""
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

    for p in ALL_PROVIDERS:
        p["status"] = check_status(p.get("status_url"))

    output = {
        "updated_at": now_str,
        "count": len(ALL_PROVIDERS),
        "providers": ALL_PROVIDERS
    }

    with open("data.json", "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)

    print(f"更新完成：共收录 {len(ALL_PROVIDERS)} 个免费 API 平台与中转站。")


if __name__ == "__main__":
    main()