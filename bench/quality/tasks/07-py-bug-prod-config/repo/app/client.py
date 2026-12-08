from app.config import load_config


def build_client(tenant: str, extra_headers=None, retry=None):
    headers = {"X-Tenant": tenant}
    if extra_headers:
        headers.update(extra_headers)
    overrides = {"headers": headers}
    if retry:
        overrides["retry"] = retry
    cfg = load_config(overrides)
    return {"tenant": tenant, "config": cfg}
