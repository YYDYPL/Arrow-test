import base64
import re
import yaml
from openai import OpenAI

def _load_config():
    with open("config.yaml.txt", "r", encoding="utf-8") as f:
        return yaml.safe_load(f)

def _encode_image(image_path):
    ext = image_path.rsplit(".", 1)[-1].lower()
    mime = "image/png" if ext == "png" else "image/jpeg"
    with open(image_path, "rb") as f:
        b64 = base64.b64encode(f.read()).decode()
    return f"data:{mime};base64,{b64}"

def call_model(image_path: str, user_query: str, arrow_meta: dict = None) -> tuple[str, str, bool]:
    """Returns (raw_output, parsed_number, is_valid)"""
    cfg = _load_config()["model"]
    client = OpenAI(api_key=cfg["api_key"], base_url=cfg["base_url"])

    meta_lines = []
    if arrow_meta:
        if arrow_meta.get("category"):
            meta_lines.append(f"箭头类别：{arrow_meta['category']}")
        if arrow_meta.get("size"):
            meta_lines.append(f"箭头大小：{arrow_meta['size']}")
        if arrow_meta.get("color"):
            meta_lines.append(f"箭头颜色：{arrow_meta['color']}")
        meta_lines.append(f"有地面标识：{'是' if arrow_meta.get('has_ground_mark') else '否'}")
    meta_section = ("\n图片标注信息：\n" + "\n".join(meta_lines)) if meta_lines else ""

    prompt = f"""你是导航方向识别模型。

请根据图片中已经标注的箭头编号，以及用户的导航需求，选择最符合用户意图的箭头编号。{meta_section}

用户需求：{user_query}

输出要求：
只能输出一个箭头编号。
不要解释。
不要输出坐标。
不要输出 JSON。
不要输出任何其他文字。"""

    resp = client.chat.completions.create(
        model=cfg["endpoint"],
        messages=[{"role": "user", "content": [
            {"type": "image_url", "image_url": {"url": _encode_image(image_path)}},
            {"type": "text", "text": prompt},
        ]}],
        max_tokens=cfg.get("max_tokens", 16),
        temperature=cfg.get("temperature", 0.3),
        timeout=cfg.get("request_timeout_s", 60),
    )

    raw = resp.choices[0].message.content.strip()
    is_valid = bool(re.fullmatch(r"\d+", raw))
    parsed = raw if is_valid else ""
    return raw, parsed, is_valid
