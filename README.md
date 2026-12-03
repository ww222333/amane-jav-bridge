# amane-jav-bridge

只读挂载 Amane 的 `amane.db`，对外提供自定义资料源接口：

`GET /amane/{code}.json`

不再走 Amane HTTP API / Bearer Token。改字段映射时看返回 JSON 或 `/amane/fields`。

## 飞牛 compose

```yaml
services:
  amane-jav-bridge:
    image: ghcr.io/ww222333/amane-jav-bridge:latest
    pull_policy: always
    container_name: amane-jav-bridge
    ports:
      - "8787:8787"
    environment:
      AMANE_DATA_DIR: /amane-data
      AMANE_PUBLIC_URL: "http://192.168.1.4:8000"
      AMANE_IMAGE_TOKEN: ""
    volumes:
      - /你的Amane数据目录:/amane-data:ro
    restart: unless-stopped
```

`AMANE_IMAGE_TOKEN` 留空会读 `/amane-data/image_token`。封面 URL 依赖 `AMANE_PUBLIC_URL`。

试查：

- `http://飞牛IP:8787/health`
- `http://飞牛IP:8787/amane/fields`
- `http://飞牛IP:8787/amane/SSIS-308.json`
