# amane-jav-bridge

把 Amane 片库转成「自定义资料源」可用的 `{code}` JSON 接口。

## 飞牛部署

```bash
cd /vol5/1000/docker
git clone https://github.com/ww222333/amane-jav-bridge.git
cd amane-jav-bridge
# 编辑 compose.yaml：填 AMANE_TOKEN，按需改 AMANE_URL
docker compose up -d --build
```

试查：`http://飞牛IP:8787/amane/番号.json`

自定义资料源接口：`https://你的域名/amane/{code}.json`  
字段示例：`code` → `code`，`title` → `title`
