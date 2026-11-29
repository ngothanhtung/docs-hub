"""Sinh Postman collection cho DocsHub API. Chạy lại script này khi thêm endpoint."""
import json


def tests(*lines):
    return [{"listen": "test", "script": {"type": "text/javascript", "exec": list(lines)}}]


def req(
    name,
    method,
    path,
    body=None,
    formdata=None,
    test_lines=(),
    token=None,
    description=None,
    query=None,
):
    url_path = path.lstrip("/").split("/")
    raw = "{{baseUrl}}/" + path.lstrip("/")
    url = {"raw": raw, "host": ["{{baseUrl}}"], "path": url_path}
    if query:
        url["query"] = [{"key": k, "value": v} for k, v in query]
        url["raw"] += "?" + "&".join(f"{k}={v}" for k, v in query)
    r = {"method": method, "header": [], "url": url}
    if body is not None:
        r["header"].append({"key": "Content-Type", "value": "application/json"})
        r["body"] = {
            "mode": "raw",
            "raw": json.dumps(body, ensure_ascii=False, indent=2),
            "options": {"raw": {"language": "json"}},
        }
    elif formdata is not None:
        r["body"] = {"mode": "formdata", "formdata": formdata}
    if token == "none":
        r["auth"] = {"type": "noauth"}
    elif token:
        r["auth"] = {"type": "bearer", "bearer": [{"key": "token", "value": token, "type": "string"}]}
    if description:
        r["description"] = description
    item = {"name": name, "request": r}
    if test_lines:
        item["event"] = tests(*test_lines)
    return item


def status(code):
    return f'pm.test("Status {code}", () => pm.response.to.have.status({code}));'


DRAFT = "\n".join([
    "---",
    "title: Provider và Dependency Injection",
    "slug: provider",
    "sidebar_position: 1",
    "---",
    "",
    ":::tip[Ghi nhớ]",
    "Provider được tiêm qua constructor.",
    ":::",
    "",
    "## Tạo provider",
    "",
    '```ts title="cats.service.ts" {1}',
    "@Injectable()",
    "export class CatsService {}",
    "```",
    "",
    "Công thức $E = mc^2$.",
])

folders = [
    {
        "name": "0. Health & Public",
        "item": [
            req(
                "Health check",
                "GET",
                "/health",
                token="none",
                test_lines=[status(200), 'pm.test("DB up", () => pm.expect(pm.response.json().database).to.eql("up"));'],
            ),
            req(
                "Cấu hình công khai",
                "GET",
                "/settings/public",
                token="none",
                description="Trả về tên site, khẩu hiệu, cờ cho phép đăng ký/Google, thông báo và trạng thái bảo trì.",
                test_lines=[status(200)],
            ),
        ],
    },
    {
        "name": "1. Auth",
        "item": [
            req(
                "Đăng nhập admin",
                "POST",
                "/auth/login",
                token="none",
                body={"email": "{{adminEmail}}", "password": "{{adminPassword}}"},
                description="Admin được tạo bởi `pnpm db:seed`. Lưu access token vào biến `accessToken` (dùng mặc định cho mọi request).",
                test_lines=[
                    status(200),
                    "const body = pm.response.json();",
                    'pm.collectionVariables.set("accessToken", body.accessToken);',
                    'pm.collectionVariables.set("adminToken", body.accessToken);',
                ],
            ),
            req(
                "Thông tin tài khoản (me)",
                "GET",
                "/auth/me",
                test_lines=[status(200), 'pm.test("Là admin", () => pm.expect(pm.response.json().systemRole).to.eql("ADMIN"));'],
            ),
            req(
                "Refresh token (dùng cookie)",
                "POST",
                "/auth/refresh",
                token="none",
                description="Không cần body: Postman tự gửi cookie `docshub_rt` nhận được lúc đăng nhập. Mỗi lần gọi, cookie được xoay sang token mới.",
                test_lines=[
                    status(200),
                    'pm.collectionVariables.set("accessToken", pm.response.json().accessToken);',
                    'pm.collectionVariables.set("adminToken", pm.response.json().accessToken);',
                ],
            ),
            req(
                "Đăng ký học viên",
                "POST",
                "/auth/register",
                token="none",
                body={"email": "{{learnerEmail}}", "password": "Matkhau@123", "name": "Học viên Postman"},
                description="Pre-request script tạo email ngẫu nhiên để chạy lại collection nhiều lần không bị trùng.",
                test_lines=[
                    status(201),
                    "const body = pm.response.json();",
                    'pm.collectionVariables.set("learnerToken", body.accessToken);',
                    'pm.collectionVariables.set("learnerId", body.user.id);',
                ],
            ),
            req(
                "Đăng ký biên tập viên",
                "POST",
                "/auth/register",
                token="none",
                body={"email": "{{editorEmail}}", "password": "Matkhau@123", "name": "Biên tập Postman"},
                description="Tạo tài khoản phụ để thử thêm/sửa/xoá thành viên và chuyển chủ khoá ở phần quản trị.",
                test_lines=[
                    status(201),
                    "const body = pm.response.json();",
                    'pm.collectionVariables.set("editorToken", body.accessToken);',
                    'pm.collectionVariables.set("editorId", body.user.id);',
                ],
            ),
            req(
                "Đăng nhập Google (tham khảo)",
                "POST",
                "/auth/google",
                token="none",
                body={"idToken": "{{googleIdToken}}"},
                description="Cần cấu hình `GOOGLE_CLIENT_ID` ở API và truyền Google ID token thật vào biến `googleIdToken`.",
            ),
        ],
    },
    {
        "name": "2. Users",
        "item": [
            req(
                "Cập nhật hồ sơ cá nhân (me)",
                "PATCH",
                "/users/me",
                body={"name": "Quản trị viên"},
                description="Có thể đổi `name`, `avatarUrl` hoặc `theme` (`docshub`, `mint`, `maple`, ... hoặc `null` để theo khoá học).",
                test_lines=[status(200)],
            ),
            req("Danh sách người dùng (admin)", "GET", "/users", query=[("q", "postman")], test_lines=[status(200)]),
            req(
                "Cập nhật vai trò / khoá tài khoản (admin)",
                "PATCH",
                "/users/{{learnerId}}",
                body={"systemRole": "USER"},
                description="Đổi `systemRole` thành `INSTRUCTOR` để người đó được tạo khoá học, hoặc `isActive: false` để khoá tài khoản.",
                test_lines=[status(200)],
            ),
        ],
    },
    {
        "name": "3. Khoá học, Thành viên & Lớp",
        "item": [
            req(
                "Tạo khoá học",
                "POST",
                "/courses",
                body={"title": "Lập trình NestJS cơ bản", "description": "Khoá học thử bằng Postman", "versionLabel": "2026"},
                description="Slug tự sinh từ tiêu đề; trùng thì thêm hậu tố -2, -3...",
                test_lines=[
                    status(201),
                    "const body = pm.response.json();",
                    'pm.collectionVariables.set("courseId", body.id);',
                    'pm.collectionVariables.set("courseSlug", body.slug);',
                    'pm.collectionVariables.set("versionId", body.versions[0].id);',
                    'pm.collectionVariables.set("versionSlug", body.versions[0].slug);',
                ],
            ),
            req("Danh sách khoá học của tôi", "GET", "/courses", test_lines=[status(200)]),
            req("Chi tiết khoá học (theo slug)", "GET", "/courses/{{courseSlug}}", test_lines=[status(200)]),
            req(
                "Cập nhật thông tin & theme khoá học",
                "PATCH",
                "/courses/{{courseId}}",
                body={"description": "Khoá học thử bằng Postman (đã cập nhật)", "theme": "docshub"},
                test_lines=[status(200)],
            ),
            req("Lưu trữ khoá học", "POST", "/courses/{{courseId}}/archive", test_lines=[status(200)]),
            req("Khôi phục khoá học", "POST", "/courses/{{courseId}}/unarchive", test_lines=[status(200)]),
            req(
                "Thêm thành viên (biên tập viên)",
                "POST",
                "/courses/{{courseId}}/members",
                body={"email": "{{editorEmail}}", "role": "EDITOR"},
                test_lines=[status(201)],
            ),
            req(
                "Ghi danh học viên hàng loạt",
                "POST",
                "/courses/{{courseId}}/members/enroll",
                body={"emails": ["{{learnerEmail}}", "chua-co-tai-khoan@example.com"]},
                test_lines=[
                    status(200),
                    'pm.test("Đã ghi danh", () => pm.expect(pm.response.json().enrolled).to.have.length(1));',
                ],
            ),
            req("Danh sách thành viên", "GET", "/courses/{{courseId}}/members", test_lines=[status(200)]),
            req(
                "Đổi vai trò / lớp thành viên",
                "PATCH",
                "/courses/{{courseId}}/members/{{editorId}}",
                body={"role": "EDITOR", "cohortId": None},
                test_lines=[status(200)],
            ),
            req(
                "Tạo lớp học (cohort)",
                "POST",
                "/courses/{{courseId}}/cohorts",
                body={"name": "K2026-01", "versionId": "{{versionId}}"},
                test_lines=[status(201), 'pm.collectionVariables.set("cohortId", pm.response.json().id);'],
            ),
            req("Danh sách lớp học", "GET", "/courses/{{courseId}}/cohorts", test_lines=[status(200)]),
            req(
                "Cập nhật lớp học",
                "PATCH",
                "/cohorts/{{cohortId}}",
                body={"name": "K2026-01A"},
                test_lines=[status(200)],
            ),
            req("Xoá lớp học", "DELETE", "/cohorts/{{cohortId}}", test_lines=[status(204)]),
            req("Xoá thành viên khỏi khoá", "DELETE", "/courses/{{courseId}}/members/{{editorId}}", test_lines=[status(204)]),
        ],
    },
    {
        "name": "4. Studio (soạn bài, lịch sử, assets, import)",
        "item": [
            req(
                "Tạo nhóm bài",
                "POST",
                "/versions/{{versionId}}/categories",
                body={"label": "Kiến trúc", "icon": "layers"},
                test_lines=[
                    status(201),
                    'pm.collectionVariables.set("categoryId", pm.response.json().id);',
                    'pm.collectionVariables.set("categorySlug", pm.response.json().slug);',
                ],
            ),
            req(
                "Cập nhật nhóm bài",
                "PATCH",
                "/categories/{{categoryId}}",
                body={"description": "Module, Controller, Provider"},
                test_lines=[status(200)],
            ),
            req(
                "Tạo nhóm bài tạm (để thử xoá)",
                "POST",
                "/versions/{{versionId}}/categories",
                body={"label": "Nhóm tạm"},
                test_lines=[status(201), 'pm.collectionVariables.set("tempCategoryId", pm.response.json().id);'],
            ),
            req("Xoá nhóm bài tạm", "DELETE", "/categories/{{tempCategoryId}}", test_lines=[status(204)]),
            req(
                "Tạo bài viết",
                "POST",
                "/versions/{{versionId}}/docs",
                body={"title": "Provider", "categoryId": "{{categoryId}}"},
                test_lines=[status(201), 'pm.collectionVariables.set("docId", pm.response.json().id);'],
            ),
            req(
                "Autosave bản nháp",
                "PUT",
                "/docs/{{docId}}/draft",
                body={"source": DRAFT},
                description="Autosave: chỉ ghi bản nháp, không tạo revision. Title/slug/sidebar_position đồng bộ từ frontmatter.",
                test_lines=[
                    status(200),
                    "const doc = pm.response.json().doc;",
                    'pm.collectionVariables.set("docSlug", doc.slug);',
                    'pm.collectionVariables.set("sourceUpdatedAt", doc.sourceUpdatedAt);',
                ],
            ),
            req(
                "Lưu (Ctrl+S) tạo revision",
                "PUT",
                "/docs/{{docId}}/draft",
                body={"source": DRAFT, "baseUpdatedAt": "{{sourceUpdatedAt}}", "createRevision": True, "message": "Bản đầu tiên"},
                test_lines=[
                    status(200),
                    'pm.test("Có revision", () => pm.expect(pm.response.json().revision.number).to.eql(1));',
                ],
            ),
            req(
                "Preview render",
                "POST",
                "/render/preview",
                body={"versionId": "{{versionId}}", "source": ":::warning\nCẩn thận\n:::\n\n[Link hỏng](./khong-co.md)"},
                description="Trả về `html`, `toc`, `frontmatter`, `warnings` (lint).",
                test_lines=[
                    status(200),
                    'pm.test("Có cảnh báo link hỏng", () => pm.expect(pm.response.json().warnings[0].rule).to.eql("broken-link"));',
                ],
            ),
            req("Xem bài trong editor", "GET", "/docs/{{docId}}", test_lines=[status(200)]),
            req("Đổi slug bài viết", "PATCH", "/docs/{{docId}}", body={"slug": "provider"}, test_lines=[status(200)]),
            req("Khoá mềm bài đang soạn", "POST", "/docs/{{docId}}/lock", body={"force": False}, test_lines=[status(200)]),
            req("Mở khoá mềm bài viết", "DELETE", "/docs/{{docId}}/lock", test_lines=[status(204)]),
            req(
                "Gửi duyệt bài viết",
                "POST",
                "/docs/{{docId}}/submit",
                description="Biên tập viên dùng khi cần gửi chủ khoá duyệt (chuyển trạng thái sang `IN_REVIEW`).",
                test_lines=[status(200), 'pm.test("Chờ duyệt", () => pm.expect(pm.response.json().doc.status).to.eql("IN_REVIEW"));'],
            ),
            req(
                "Xuất bản",
                "POST",
                "/docs/{{docId}}/publish",
                body={"message": "Xuất bản lần đầu"},
                description="Chỉ OWNER. Thêm `publishAt` (ISO) để hẹn giờ mở bài.",
                test_lines=[
                    status(200),
                    'pm.test("Đã xuất bản", () => pm.expect(pm.response.json().doc.status).to.eql("PUBLISHED"));',
                ],
            ),
            req("Gỡ xuất bản", "POST", "/docs/{{docId}}/unpublish", test_lines=[status(200)]),
            req("Lưu trữ bài viết", "POST", "/docs/{{docId}}/archive", test_lines=[status(200)]),
            req("Khôi phục bài viết từ lưu trữ", "POST", "/docs/{{docId}}/unarchive", test_lines=[status(200)]),
            req("Xuất bản lại cho học viên đọc", "POST", "/docs/{{docId}}/publish", body={"message": "Xuất bản lại"}, test_lines=[status(200)]),
            req("Lịch sử revision", "GET", "/docs/{{docId}}/revisions", test_lines=[status(200)]),
            req("Chi tiết revision #1", "GET", "/docs/{{docId}}/revisions/1", test_lines=[status(200)]),
            req(
                "Khôi phục revision #1",
                "POST",
                "/docs/{{docId}}/revisions/1/restore",
                test_lines=[status(200)],
            ),
            req("Xuất bản sau khi khôi phục", "POST", "/docs/{{docId}}/publish", body={"message": "Xuất bản bản khôi phục"}, test_lines=[status(200)]),
            req("Cây nội dung Studio", "GET", "/versions/{{versionId}}/tree", test_lines=[status(200)]),
            req(
                "Sắp xếp cây sidebar",
                "PATCH",
                "/versions/{{versionId}}/tree",
                body={"categories": [{"id": "{{categoryId}}", "parentId": None, "position": 0}], "docs": [{"id": "{{docId}}", "categoryId": "{{categoryId}}", "position": 0}]},
                test_lines=[status(200)],
            ),
            req(
                "Tạo bài tạm (để thử xoá)",
                "POST",
                "/versions/{{versionId}}/docs",
                body={"title": "Bài tạm"},
                test_lines=[status(201), 'pm.collectionVariables.set("tempDocId", pm.response.json().id);'],
            ),
            req("Xoá bài tạm", "DELETE", "/docs/{{tempDocId}}", test_lines=[status(204)]),
            req(
                "Xin URL upload ảnh (S3 presigned PUT)",
                "POST",
                "/courses/{{courseId}}/assets",
                body={"filename": "diagram.png", "contentType": "image/png", "size": 1024},
                description="Bước 1: trả về `upload.url` để client PUT thẳng lên S3/RustFS.",
                test_lines=[status(201), 'pm.collectionVariables.set("assetId", pm.response.json().asset.id);'],
            ),
            req("Danh sách ảnh của khoá học", "GET", "/courses/{{courseId}}/assets", test_lines=[status(200)]),
            req(
                "Xác nhận đã upload ảnh lên S3 (tham khảo)",
                "POST",
                "/assets/{{assetId}}/complete",
                description="Bước 2 sau khi đã PUT file nhị phân lên `upload.url`. Nếu chưa PUT file thật lên S3, API trả 400.",
            ),
            req(
                "Xem ảnh theo id (tham khảo)",
                "GET",
                "/assets/{{assetId}}",
                description="Trả 302 chuyển hướng tới URL S3 đã ký sau khi kiểm tra quyền và xác nhận ảnh đã upload xong.",
            ),
            req(
                "Xoá ảnh (tham khảo)",
                "DELETE",
                "/assets/{{assetId}}",
                description="Chỉ OWNER. Xoá file trên S3 và bản ghi Asset.",
            ),
            req(
                "Nhập tài liệu Docusaurus/Mintlify (tham khảo)",
                "POST",
                "/versions/{{versionId}}/import",
                formdata=[
                    {"key": "format", "value": "auto", "type": "text"},
                    {"key": "dryRun", "value": "true", "type": "text"},
                    {"key": "publish", "value": "false", "type": "text"},
                    {"key": "files", "type": "file", "src": []},
                ],
                description="Chọn file `.zip` hoặc các file `.md`/`.mdx` + ảnh vào field `files` trên tab Body -> form-data.",
            ),
        ],
    },
    {
        "name": "5. Học viên đọc bài",
        "item": [
            req(
                "Sidebar khoá học",
                "GET",
                "/read/{{courseSlug}}/tree",
                token="{{learnerToken}}",
                test_lines=[
                    status(200),
                    'pm.test("Có bài vừa xuất bản", () => pm.expect(JSON.stringify(pm.response.json().tree)).to.include(pm.collectionVariables.get("docSlug")));',
                ],
            ),
            req(
                "Trang bài viết",
                "GET",
                "/read/{{courseSlug}}/page",
                token="{{learnerToken}}",
                query=[("path", "{{categorySlug}}/{{docSlug}}")],
                test_lines=[
                    status(200),
                    'pm.test("Có HTML admonition", () => pm.expect(pm.response.json().doc.html).to.include("admonition-tip"));',
                ],
            ),
            req("Học viên không vào được Studio", "GET", "/docs/{{docId}}", token="{{learnerToken}}", test_lines=[status(403)]),
            req(
                "Tìm kiếm trong khoá",
                "GET",
                "/read/{{courseSlug}}/search",
                token="{{learnerToken}}",
                query=[("q", "tiem qua constructor")],
                description="Meilisearch, gõ không dấu vẫn ra. Chỉ mục được lập lại ~1,5 giây sau khi xuất bản, nên chạy ngay sau bước Xuất bản có thể chưa có kết quả.",
                test_lines=[status(200)],
            ),
            req(
                "Nhịp đọc (tiến độ)",
                "PUT",
                "/progress/{{docId}}",
                token="{{learnerToken}}",
                body={"scrollPct": 95, "secondsDelta": 40},
                description="Trang đọc gửi mỗi 15 giây. Tự hoàn thành khi cuộn ≥ 90% và tổng thời gian ≥ 30 giây.",
                test_lines=[status(200), 'pm.test("Tự hoàn thành", () => pm.expect(pm.response.json().completed).to.eql(true));'],
            ),
            req(
                "Đánh dấu hoàn thành thủ công",
                "POST",
                "/progress/{{docId}}/complete",
                token="{{learnerToken}}",
                body={"completed": True},
                test_lines=[status(200)],
            ),
            req(
                "Tiến độ trong khoá",
                "GET",
                "/me/progress",
                token="{{learnerToken}}",
                query=[("course", "{{courseSlug}}")],
                test_lines=[
                    status(200),
                    'pm.test("Đã xong 1 bài", () => pm.expect(pm.response.json().completedDocIds).to.include(pm.collectionVariables.get("docId")));',
                ],
            ),
            req("Tổng hợp tiến độ mọi khoá", "GET", "/me/progress/summary", token="{{learnerToken}}", test_lines=[status(200)]),
            req(
                "Lưu bài (bookmark)",
                "POST",
                "/me/bookmarks",
                token="{{learnerToken}}",
                body={"docId": "{{docId}}", "anchor": "", "label": "Provider"},
                description="`anchor` rỗng = lưu cả bài; điền id heading để lưu một mục.",
                test_lines=[status(201), 'pm.collectionVariables.set("bookmarkId", pm.response.json().id);'],
            ),
            req("Đã lưu của tôi", "GET", "/me/bookmarks", token="{{learnerToken}}", test_lines=[status(200)]),
            req("Xoá bookmark", "DELETE", "/me/bookmarks/{{bookmarkId}}", token="{{learnerToken}}", test_lines=[status(204)]),
            req(
                "Tạo ghi chú",
                "POST",
                "/me/notes",
                token="{{learnerToken}}",
                body={"docId": "{{docId}}", "quote": "Provider được tiêm qua constructor.", "content": "Nhớ thêm @Injectable()"},
                test_lines=[status(201), 'pm.collectionVariables.set("noteId", pm.response.json().id);'],
            ),
            req("Danh sách ghi chú của tôi", "GET", "/me/notes", token="{{learnerToken}}", test_lines=[status(200)]),
            req(
                "Sửa ghi chú",
                "PATCH",
                "/me/notes/{{noteId}}",
                token="{{learnerToken}}",
                body={"content": "Nhớ thêm @Injectable() vào service"},
                test_lines=[status(200)],
            ),
            req("Xoá ghi chú", "DELETE", "/me/notes/{{noteId}}", token="{{learnerToken}}", test_lines=[status(204)]),
            req(
                "Đánh giá bài",
                "PUT",
                "/docs/{{docId}}/feedback",
                token="{{learnerToken}}",
                body={"helpful": False, "comment": "Cần thêm ví dụ"},
                test_lines=[status(200)],
            ),
        ],
    },
    {
        "name": "5b. Thống kê (chủ khoá)",
        "item": [
            req(
                "Dashboard khoá học",
                "GET",
                "/analytics/courses/{{courseId}}",
                query=[("days", "30")],
                description="`days` = 7 | 30 | 90, `version` = slug (mặc định version hiện hành). Chỉ OWNER.",
                test_lines=[
                    status(200),
                    'pm.test("Có 1 học viên hoàn thành", () => pm.expect(pm.response.json().docs[0].completed).to.eql(1));',
                ],
            ),
        ],
    },
    {
        "name": "6. Version",
        "item": [
            req(
                "Cắt version mới",
                "POST",
                "/courses/{{courseId}}/versions",
                body={"label": "2027", "copyFromVersionId": "{{versionId}}", "makeCurrent": False},
                description="Sao chép toàn bộ cây bài sang version mới. `makeCurrent: true` để học viên mặc định đọc version này.",
                test_lines=[status(201), 'pm.collectionVariables.set("newVersionId", pm.response.json().id);'],
            ),
            req("Danh sách version", "GET", "/courses/{{courseId}}/versions", test_lines=[status(200)]),
            req(
                "Cập nhật version (đổi tên / khoá)",
                "PATCH",
                "/versions/{{newVersionId}}",
                body={"label": "K2027", "frozen": False},
                test_lines=[status(200)],
            ),
            req("Đặt version mới làm hiện hành", "POST", "/versions/{{newVersionId}}/make-current", test_lines=[status(200)]),
            req("Khôi phục version cũ làm hiện hành", "POST", "/versions/{{versionId}}/make-current", test_lines=[status(200)]),
            req("Xoá version phụ", "DELETE", "/versions/{{newVersionId}}", test_lines=[status(204)]),
        ],
    },
    {
        "name": "7. Quản trị hệ thống (ADMIN)",
        "item": [
            req("Tổng quan hệ thống", "GET", "/admin/overview", query=[("days", "30")], test_lines=[status(200)]),
            req("Danh sách khoá học (admin)", "GET", "/admin/courses", test_lines=[status(200)]),
            req("Xem cài đặt hệ thống", "GET", "/admin/settings", test_lines=[status(200)]),
            req(
                "Cập nhật cài đặt hệ thống",
                "PATCH",
                "/admin/settings",
                body={"general": {"siteName": "DocsHub"}},
                test_lines=[status(200)],
            ),
            req("Tình trạng hệ thống", "GET", "/admin/system", test_lines=[status(200)]),
            req("Nhật ký quản trị", "GET", "/admin/audit", query=[("limit", "20")], test_lines=[status(200)]),
            req("Lập lại chỉ mục tìm kiếm", "POST", "/admin/search/reindex", test_lines=[status(200)]),
            req(
                "Tạo khoá tạm (thử chuyển chủ & xoá)",
                "POST",
                "/courses",
                body={"title": "Khoá tạm Postman"},
                test_lines=[status(201), 'pm.collectionVariables.set("tempCourseId", pm.response.json().id);'],
            ),
            req(
                "Chuyển chủ khoá học",
                "PATCH",
                "/admin/courses/{{tempCourseId}}/owner",
                body={"userId": "{{editorId}}"},
                test_lines=[status(200)],
            ),
            req("Xoá vĩnh viễn khoá tạm", "DELETE", "/courses/{{tempCourseId}}", test_lines=[status(204)]),
        ],
    },
    {
        "name": "8. Đăng xuất",
        "item": [
            req("Đăng xuất", "POST", "/auth/logout", token="none", test_lines=[status(204)]),
            req("Refresh sau đăng xuất bị từ chối", "POST", "/auth/refresh", token="none", test_lines=[status(401)]),
        ],
    },
]

# Email ngẫu nhiên cho mỗi lần chạy để có thể chạy lại collection nhiều lần.
folders[1]["item"][3]["event"].insert(
    0,
    {
        "listen": "prerequest",
        "script": {
            "type": "text/javascript",
            "exec": ['pm.collectionVariables.set("learnerEmail", `hocvien.postman.${Date.now()}@example.com`);'],
        },
    },
)
folders[1]["item"][4]["event"].insert(
    0,
    {
        "listen": "prerequest",
        "script": {
            "type": "text/javascript",
            "exec": ['pm.collectionVariables.set("editorEmail", `bientap.postman.${Date.now()}@example.com`);'],
        },
    },
)

collection = {
    "info": {
        "name": "DocsHub API",
        "description": "Các endpoint của DocsHub API. Có thể chạy theo thứ tự từ trên xuống (Run collection); "
        "token và id được tự lưu vào biến collection sau mỗi request.",
        "schema": "https://schema.getpostman.com/json/collection/v2.1.0/collection.json",
    },
    "auth": {"type": "bearer", "bearer": [{"key": "token", "value": "{{accessToken}}", "type": "string"}]},
    "variable": [
        {"key": k, "value": ""}
        for k in [
            "accessToken",
            "adminToken",
            "learnerToken",
            "learnerId",
            "learnerEmail",
            "editorToken",
            "editorId",
            "editorEmail",
            "googleIdToken",
            "courseId",
            "courseSlug",
            "tempCourseId",
            "cohortId",
            "versionId",
            "versionSlug",
            "newVersionId",
            "categoryId",
            "categorySlug",
            "tempCategoryId",
            "docId",
            "docSlug",
            "tempDocId",
            "sourceUpdatedAt",
            "assetId",
            "bookmarkId",
            "noteId",
        ]
    ],
    "item": folders,
}

environment = {
    "name": "DocsHub Local",
    "values": [
        {"key": "baseUrl", "value": "http://localhost:4999/api/v1", "enabled": True},
        {"key": "adminEmail", "value": "admin@docshub.local", "enabled": True},
        {"key": "adminPassword", "value": "Admin@123456", "type": "secret", "enabled": True},
    ],
}

with open("DocsHub.postman_collection.json", "w", encoding="utf-8") as f:
    json.dump(collection, f, ensure_ascii=False, indent=2)
with open("DocsHub.local.postman_environment.json", "w", encoding="utf-8") as f:
    json.dump(environment, f, ensure_ascii=False, indent=2)
print("ok")
