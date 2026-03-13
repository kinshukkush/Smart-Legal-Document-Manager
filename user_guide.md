# User Guide — Smart Legal Document Manager

This guide explains how to use every feature of the Smart Legal Document Manager API.  
All examples use `curl`. You can also use the interactive Swagger UI at **http://127.0.0.1:8000/docs**.

---

## 1. How to Run the Server

```bash
# From inside the smart_doc_manager/ directory
cd smart_doc_manager

# Activate your virtual environment (Windows)
venv\Scripts\activate

# Install dependencies (first time only)
pip install -r requirements.txt

# Start the server
uvicorn app.main:app --reload
```

- Server runs at: `http://127.0.0.1:8000`
- Swagger UI: `http://127.0.0.1:8000/docs`
- ReDoc: `http://127.0.0.1:8000/redoc`

Make sure **MongoDB is running** before starting the server.  
Default connection: `mongodb://localhost:27017`

---

## 2. How to Create a Document

Send a `POST` request to `/documents/` with:
- `title` — name of the document
- `content` — the initial text content
- `created_by` — author identifier

```bash
curl -X POST http://localhost:8000/documents/ \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Service Agreement",
    "content": "This agreement is between Client A and Vendor B.",
    "created_by": "alice@lawfirm.com"
  }'
```

**Response:**
```json
{
  "id": "663f1a2b4c5d6e7f8a9b0c1d",
  "title": "Service Agreement",
  "created_by": "alice@lawfirm.com",
  "created_at": "2024-05-10T10:00:00Z",
  "deleted": false
}
```

> **Note:** Version 1 is automatically created alongside the document.  
> The document record itself does **not** store content — content lives in Versions.

---

## 3. How to Upload a New Version

To update the content of an existing document, `POST` to `/versions/{doc_id}`.  
The old content is **never overwritten** — a new version is created.

```bash
curl -X POST http://localhost:8000/versions/663f1a2b4c5d6e7f8a9b0c1d \
  -H "Content-Type: application/json" \
  -d '{
    "content": "This agreement is between Client A, Client B, and Vendor C.",
    "created_by": "bob@lawfirm.com"
  }'
```

**Response:**
```json
{
  "id": "663f2b3c4d5e6f7a8b9c0d1e",
  "document_id": "663f1a2b4c5d6e7f8a9b0c1d",
  "version_number": 2,
  "content": "This agreement is between Client A, Client B, and Vendor C.",
  "created_by": "bob@lawfirm.com",
  "created_at": "2024-05-10T11:00:00Z",
  "deleted": false
}
```

> A background notification is triggered automatically if the content changed by 40% or more.

---

## 4. How to Compare Two Versions

Use `GET /compare` with query parameters `version1` and `version2` (both are Version IDs).

```bash
curl "http://localhost:8000/compare?version1=663f...&version2=663g..."
```

**Response:**
```json
{
  "version1_id": "663f...",
  "version2_id": "663g...",
  "version1_number": 1,
  "version2_number": 2,
  "summary": {
    "added": 1,
    "removed": 1,
    "unchanged": 0
  },
  "diff": [
    { "type": "removed", "content": "This agreement is between Client A and Vendor B." },
    { "type": "added",   "content": "This agreement is between Client A, Client B, and Vendor C." }
  ]
}
```

Each diff line has a `type`:
- `added` — line exists in version2 but not version1
- `removed` — line exists in version1 but not version2
- `unchanged` — line is identical in both versions

---

## 5. How to Update the Document Title

To change only the title (no new version is created):

```bash
curl -X PUT http://localhost:8000/document/663f1a2b4c5d6e7f8a9b0c1d/title \
  -H "Content-Type: application/json" \
  -d '{"title": "Master Service Agreement"}'
```

**Response:**
```json
{
  "message": "Document title updated successfully.",
  "detail": "New title: 'Master Service Agreement'"
}
```

> Content and version history remain completely unchanged.

---

## 6. How to Delete

### Soft-Delete a Document (Preserves All Versions)

```bash
curl -X DELETE http://localhost:8000/documents/663f1a2b4c5d6e7f8a9b0c1d
```

The document is flagged `deleted=true`. All versions remain in the database for audit purposes.

### Hard-Delete a Document (Removes Document + All Versions)

```bash
curl -X DELETE http://localhost:8000/documents/663f1a2b4c5d6e7f8a9b0c1d/hard
```

> Use with caution — this is **permanent**.

### Soft-Delete a Single Version (Document is Unaffected)

```bash
curl -X DELETE http://localhost:8000/versions/<version_id>
```

The version is flagged `deleted=true`. The parent document and other versions are not changed.

---

## 7. How Notifications Work

### Trigger Condition

After every new version upload, the system automatically:

1. Retrieves the **previous version's content**.
2. Computes the similarity ratio using `difflib.SequenceMatcher`.
3. If the content has changed by **40% or more**, a notification is triggered.

### What Happens When Triggered

- A log entry is printed to the server console:
  ```
  [NOTIFICATION] Document [doc_id] — Version 3 has significant changes compared to the previous version.
  ```
- A record is saved in the `notifications` MongoDB collection:
  ```json
  {
    "document_id": "663f...",
    "message": "Document [...] — Version 3 has significant changes...",
    "created_at": "2024-05-10T12:00:00Z"
  }
  ```

### Non-Blocking

Notifications run as **FastAPI BackgroundTasks**. The HTTP response is returned to the caller immediately — the user never waits for the notification to complete.

---

## Helpful Tips

- Use `GET /documents/` to list all active documents.
- Use `GET /versions/{doc_id}` to list all versions for a document.
- Use `GET /versions/{doc_id}/{version_number}` to fetch a specific version.
- Use `GET /` to check if the server is running.
- All times are stored and returned in **UTC**.
