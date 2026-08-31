# 鉴真协议速查 · Meiya PICO AI Detection V2

> 完整版见仓库 `docs/protocol.md`；本文为 Agent Skill 自包含摘要。

## 认证

请求头：`X-Deepfake-Api-Key: dfk_xx...`（联系管理员获取）

## 端点

### 1. 文件上传检测（同步）

```
POST {DETECTOR_API_BASE}/ai/deepfakeApi        # 默认 https://aigc.ai300188.cn:9009
Content-Type: multipart/form-data
```

| 字段            | 类型   | 必选 | 说明                                    |
|-----------------|--------|------|-----------------------------------------|
| `multipartFile` | file   | 是   | 图片/视频文件，最大 500MB               |
| `dataType`      | string | 是   | `"0"` 图片 / `"1"` 视频（注意是字符串） |
| `endUserId`     | string | 否   | 终端用户标识                            |

### 2. URL 检测（同步）

```
POST {DETECTOR_API_BASE}/ai/deepfakeApi/urlDetect
Content-Type: application/json
```

| 字段        | 类型   | 必选 | 说明                                     |
|-------------|--------|------|------------------------------------------|
| `fileUrl`   | string | 是   | 公网 http/https 直链，最大 500MB         |
| `dataType`  | int    | 是   | `0` 图片 / `1` 视频（注意是整数）        |
| `endUserId` | string | 否   | 终端用户标识                             |

## 成功响应

```json
{
  "status": 200,
  "message": "success",
  "data": {
    "key": "d4cf6c39-...",          // 检测流水号 UUID
    "fakeProperty": 98.36,          // 伪造置信度 0-100
    "label": "0",                   // "0"=真实，"1"=伪造
    "faceNum": 1,                   // 图片：检出人脸数；视频为 null
    "faceInfoList": [               // 图片：逐人脸结果
      {"FaceRect": [x, y, w, h], "FakeProperty": 12.5, "Label": "0"}
    ],
    "heatMapBase64": "..."          // 可选，PNG 热力图 base64
  }
}
```

## 错误与限制

| 场景                  | 表现                              |
|-----------------------|-----------------------------------|
| 鉴权失败              | HTTP 401                          |
| 限流（60 次/分、1000 次/天） | HTTP 429                  |
| 业务错误              | `status != 200` + `message`       |
| 文件超限              | 500MB 上限                        |

## SDK 归一化判定（客户端本地规则）

| 协议返回            | verdict     |
|---------------------|-------------|
| `label="1"`         | `fake`      |
| `label="0"`         | `real`      |
| 其他（无效/缺失）   | `uncertain` |

`fakeProperty` 不参与判定，仅作为 confidence 参考值展示。
