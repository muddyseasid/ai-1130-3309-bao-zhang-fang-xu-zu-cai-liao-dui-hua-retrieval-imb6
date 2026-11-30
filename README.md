> 本地环境准备见 [RUNNING.md](RUNNING.md)。当前执行环境不提供 Docker，不要先尝试 `docker compose`。

# 保障房续租材料对话检索

街道住房服务坐席用它处理保障房续租追问，取得带窗口证据的材料告知或拒答凭据。续租多轮追问保留明确主体，先按辖区和生效期筛材料，再做逐段检索与可验证告知。

## 启动与演示

```bash
docker compose up -d --build --wait
docker compose exec -T app python -m housing_rag.cli answer-renewal --summary
docker compose exec -T app python -m housing_rag.cli answer-renewal --case exception --summary
docker compose exec -T app python -m housing_rag.cli inspect conversation_scope
docker compose exec -T app pytest -q
```

- 接口文档 `http://127.0.0.1:18268/docs`


调用 `/api/scenarios/regular` 或 `/api/scenarios/exception` 取业务单据，将其中的 `values` 原样 POST 到 `/api/run`。单独执行阶段时，可在接口文档里查看阶段契约。

CLI 的 `--input` 支持 JSON 文件与标准输入 `-`。`--stop-at` 可以在任一阶段停算。可将完整输出保存到文件，再执行 `verify <决策单路径> --input <原单据路径>` 核对。

[业务规格](docs/SPEC.md)
