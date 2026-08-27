# 协议说明 · v260829

本文档摘录《深伪_接口文档_v260829.pdf》的核心协议要点，完整细节以原 PDF 为准。

## 接口概述

深伪检测接口用于检测图片或视频是否为 AI 生成或伪造内容。调用此接口需要先获取 API Key 进行授权认证。

支持两种调用方式：
1. **文件上传检测**：直接上传文件进行检测
2. **URL 检测**：提供公网可访问的文件 URL，服务端下载后进行检测

两种调用方式均采用同步模式：提交后阻塞等待检测完成，一次性返回检测结果。

---

## 一、授权认证

### 1.1 获取 API Key

请联系管理员获取 API Key。在请求头中添加字段：

```
X-Deepfake-Api-Key: dfk_xx...xxxx
```

---

## 二、文件上传检测

### 请求方式

```
Method: POST
URL:    https://aigc.ai300188.cn:9009/ai/deepfakeApi
```

### 请求头

| Header              | 类型   | 必选 | 说明                          |
|---------------------|--------|------|-------------------------------|
| `Content-Type`      | string | 是   | `multipart/form-data`         |
| `X-Deepfake-Api-Key`| string | 是   | API 授权密钥                   |

### 请求参数

| 名称            | 位置 | 类型   | 必选 | 说明                                       |
|-----------------|------|--------|------|--------------------------------------------|
| `multipartFile` | body | file   | 是   | 单个图片或视频文件，最大 500MB             |
| `dataType`      | body | string | 是   | 数据类型：`"0"`（图片）/ `"1"`（视频）     |
| `endUserId`     | body | string | 否   | 终端用户标识（可选，非必填）               |

⚠️ **注意**：`dataType` 在此端点是 **string**（`"0"`/`"1"`），不是 int。

---

## 三、URL 检测

### 请求方式

```
Method: POST
URL:    https://aigc.ai300188.cn:9009/ai/deepfakeApi/urlDetect
```

### 请求头

| Header                | 类型   | 必选 | 说明          |
|-----------------------|--------|------|---------------|
| `Content-Type`        | string | 是   | `application/json` |
| `X-Deepfake-Api-Key`  | string | 是   | API 授权密钥  |

### 请求参数

| 名称         | 位置 | 类型   | 必选 | 说明                                       |
|--------------|------|--------|------|--------------------------------------------|
| `fileUrl`    | body | string | 是   | 公网 http/https URL，最大文件 500MB       |
| `dataType`   | body | int    | 是   | 数据类型：`0`（图片）/ `1`（视频）       |
| `endUserId`  | body | string | 否   | 终端用户标识（可选）                       |

⚠️ **注意**：`dataType` 在此端点是 **int**（`0`/`1`），不是 string——与文件上传端点不同。

---

## 四、同步返回格式

文件上传检测和 URL 检测返回格式一致。

### 成功返回示例（图片）

```json
{
  "status": 200,
  "message": "success",
  "data": {
    "key": "b5a5355b-ab88-40fb-b8ef-5a8492ccd1f7",
    "fakeProperty": 95.27,
    "label": "1",
    "faceNum": 2,
    "faceInfoList": [
      {"FaceRect": [120, 80, 220, 220], "FakeProperty": 95.27, "Label": "1"},
      {"FaceRect": [400, 110, 510, 250], "FakeProperty": 12.34, "Label": "0"}
    ],
    "heatMapBase64": "iVBORw0KGgoAAAANSUhEUgAA..."
  },
  "timestamp": 1765527996421
}
```

### 成功返回示例（视频）

```json
{
  "status": 200,
  "message": "success",
  "data": {
    "key": "e384e186-f610-428a-8dcb-f7be378ff9ce",
    "fakeProperty": 87.53,
    "label": "1",
    "faceNum": null,
    "faceInfoList": null
  },
  "timestamp": 1765527996421
}
```

### 字段说明

| 字段              | 类型   | 说明                              | 备注                                    |
|-------------------|--------|-----------------------------------|-----------------------------------------|
| `status`          | int    | 业务状态码                        | 200 表示成功，其他表示错误              |
| `message`         | string | 响应消息                          | `success` 表示请求成功                  |
| `data`            | object | 样本检测结果                      | 包含多个字段                            |
| ├─ `key`          | string | 数据唯一标识                      | UUID 格式                               |
| ├─ `label`        | string | 样本伪造标签                      | `"0"` = 真实；`"1"` = 伪造             |
| ├─ `fakeProperty` | float  | 伪造置信度 0-100                  | 保留两位小数                            |
| ├─ `faceNum`      | int    | 人脸数量                          | 图片可能返回；无检测到/视频时为 `null`  |
| ├─ `faceInfoList` | array  | 人脸详细信息列表                  | 见下方说明；无检测到/视频时为 `null`    |
| └─ `heatMapBase64`| string | PS 篡改热力图（base64 PNG）       | 仅图片 PS 模型检出 fake 时返回          |
| `timestamp`       | long   | 响应时间戳（毫秒级）              | -                                       |

### faceInfoList 字段说明

| 字段          | 类型   | 说明                                       | 备注                                |
|---------------|--------|--------------------------------------------|-------------------------------------|
| `FaceRect`    | array  | 人脸矩形框坐标                             | `[x, y, width, height]` 形式       |
| `FakeProperty`| float  | 该人脸的伪造置信度 0-100                   | -                                   |
| `Label`       | string | 该人脸的伪造标签                           | `"0"` = 真实；`"1"` = 伪造        |

---

## 五、错误响应

### 5.1 缺少 API Key / 无效的 API Key

HTTP Status: **401**

```json
{
  "status": 401,
  "message": "缺少 API Key，请在 Header 中添加 X-Deepfake-Api-Key",
  "data": null,
  "timestamp": 1765527996421
}
```

### 5.2 请求频率超限（分钟级）

HTTP Status: **429**

```json
{
  "status": 429,
  "message": "请求频率过高，每分钟最多允许60次请求",
  "data": null,
  "timestamp": 1765527996421
}
```

### 5.3 请求次数超限（日级）

HTTP Status: **429**

```json
{
  "status": 429,
  "message": "今日请求次数已达上限(1000次)，请明天再试",
  "data": null,
  "timestamp": 1765527996421
}
```

### 5.4 URL 不合法或不可访问

HTTP Status: **200**（业务错误，**注意 status 字段是 400**）

```json
{
  "status": 400,
  "message": "仅支持 http/https 协议的 URL",
  "data": null,
  "timestamp": 1765527996421
}
```

常见原因：
- URL 协议不是 http/https
- URL 指向内网/私有地址（SSRF 防护）
- 远程文件下载失败或超时
- 远程文件超过 500MB 大小限制

---

## 六、注意事项

1. **API Key 安全**：请妥善保管 API Key，不要在客户端代码中暴露
2. **限流机制**：每个 API Key 有独立的限流配置
   - 每分钟最多 60 次请求
   - 每天最多 1000 次请求
3. **文件大小限制**：
   - 文件上传检测：最大 500MB
   - URL 检测：远程文件最大 500MB
4. **支持格式**：
   - 图片：`jpg`、`jpeg`、`png`、`bmp`、`webp`
   - 视频：`mp4`、`avi`、`mov`、`mkv`
5. **检测模式**：本接口仅提供同步检测模式，提交后等待检测完成返回结果

---

## 七、本项目判定逻辑

本项目客户端将后端响应归一化为以下判定（可在 `.env` 中调整阈值）：

| 后端响应                                  | 归一化 verdict  |
|-------------------------------------------|------------------|
| `label="1"` 且 `fakeProperty ≥ 70`        | `fake`           |
| `label="0"` 且 `fakeProperty ≤ 30`        | `real`           |
| 其他组合                                    | `uncertain`      |

可通过环境变量调整：

```bash
DETECTOR_THRESHOLD_FAKE=70.0   # 大于此值且 label=1 → fake
DETECTOR_THRESHOLD_REAL=30.0   # 小于此值且 label=0 → real
```
