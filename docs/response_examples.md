# 响应样例

完整的 v260829 协议响应样例（从 `深伪_接口文档_v260829.pdf` 提取）。

---

## 1. 图片检测成功 · fake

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

→ 本项目归一化：`verdict="fake"`, `confidence=95.27`

---

## 2. 视频检测成功 · fake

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

→ 本项目归一化：`verdict="fake"`, `confidence=87.53`

---

## 3. 错误：缺/无效 API Key

HTTP Status: **401**

```json
{
  "status": 401,
  "message": "缺少 API Key，请在 Header 中添加 X-Deepfake-Api-Key",
  "data": null,
  "timestamp": 1765527996421
}
```

→ 本项目归一化：`verdict="error"`, `reason="鉴真 API Key 无效或缺失（401）"`

---

## 4. 错误：限流（分钟级）

HTTP Status: **429**

```json
{
  "status": 429,
  "message": "请求频率过高，每分钟最多允许60次请求",
  "data": null,
  "timestamp": 1765527996421
}
```

---

## 5. 错误：限流（日级）

HTTP Status: **429**

```json
{
  "status": 429,
  "message": "今日请求次数已达上限(1000次)，请明天再试",
  "data": null,
  "timestamp": 1765527996421
}
```

---

## 6. 错误：URL 不合法（HTTP 仍 200）

```json
{
  "status": 400,
  "message": "仅支持 http/https 协议的 URL",
  "data": null,
  "timestamp": 1765527996421
}
```

---

## 字段含义速查

```
status          int    业务状态码（200 成功；400 业务错；401 鉴权；429 限流；5xx 服务异常）
message         string 人类可读消息
data            object 成功时才有；null = 错误
├─ key          string UUID，唯一标识
├─ label        string "0"=真实，"1"=伪造
├─ fakeProperty float  0-100 伪造置信度
├─ faceNum      int    检测到的人脸数（图片才有，视频为 null）
├─ faceInfoList array  人脸详情列表（图片才有）
│  ├─ FaceRect  array  [x, y, width, height]
│  ├─ FakeProperty float 0-100
│  └─ Label     string "0"/"1"
└─ heatMapBase64 string  PS 热力图 base64
timestamp       long   毫秒级时间戳
```

---

## 本项目判定阈值（可调）

```
- label="1" 且 fakeProperty ≥ DETECTOR_THRESHOLD_FAKE (默认 70) → verdict=fake
- label="0" 且 fakeProperty ≤ DETECTOR_THRESHOLD_REAL (默认 30) → verdict=real
- 其他 → verdict=uncertain（需人工复核）
```
