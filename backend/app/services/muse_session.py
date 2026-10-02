from urllib.parse import urlparse
import time


def normalize_muse_cookies(data):
    cookies = data.get("cookies") if isinstance(data, dict) else data
    if isinstance(data, dict) and "cookies" not in data:
        if "c_user" in data or "xs" in data:
            raise ValueError("File chứa cookie Facebook. Hãy xuất cookie từ trang Muse AI đã đăng nhập.")
        raise ValueError("Hãy xuất JSON có domain cookie (Cookie-Editor hoặc Playwright storage state).")
    if not isinstance(cookies, list):
        raise ValueError("JSON phải là danh sách cookie hoặc Playwright storage state.")
    result = []
    for cookie in cookies:
        if not isinstance(cookie, dict):
            raise ValueError("Mỗi cookie phải là một đối tượng JSON.")
        domain = cookie.get("domain", "").lstrip(".").lower()
        if not domain and cookie.get("url"):
            domain = urlparse(cookie["url"]).hostname or ""
        if domain != "muse.ai" and not domain.endswith(".muse.ai"):
            continue
        if not cookie.get("name") or not isinstance(cookie.get("value"), str):
            raise ValueError("Cookie Muse AI thiếu name hoặc value hợp lệ.")
        expires = cookie.get("expires", cookie.get("expirationDate", -1))
        if not isinstance(expires, (int, float)):
            raise ValueError("Thời hạn cookie không hợp lệ.")
        if expires > 0 and expires <= time.time():
            continue
        item = {"name": cookie["name"], "value": cookie["value"],
                "domain": cookie.get("domain") or domain, "path": cookie.get("path") or "/"}
        item["expires"] = expires
        for key in ("httpOnly", "secure"):
            if key in cookie:
                item[key] = bool(cookie[key])
        same_site = {"strict": "Strict", "lax": "Lax", "none": "None", "no_restriction": "None"}.get(str(cookie.get("sameSite", "")).lower())
        if same_site:
            item["sameSite"] = same_site
        result.append(item)
    if not result:
        raise ValueError("Không có cookie Muse AI còn hạn trong file. Hãy xuất lại từ trang Muse AI đã đăng nhập.")
    return result
