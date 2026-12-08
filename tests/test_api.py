import json
import sqlite3

import pytest

import api
import database


def auth(token):
    return {"Authorization": f"Bearer {token}"}


def test_candidate_results_are_redacted(client, candidate_token, monkeypatch):
    user_id, token = candidate_token
    monkeypatch.setattr(
        api,
        "get_candidate_application_results",
        lambda application_id, requested_user_id: {
            "id": application_id,
            "job_title": "Data Analyst",
            "status": "completed",
            "results": {
                "cv_extraction": {"name": "PRIVATE-CV-NAME"},
                "documents_extraction": {"cin": "PRIVATE-CIN"},
                "verification_result": {
                    "verification_status": "warning",
                    "inconsistencies": ["PRIVATE-DOCUMENT-DATA"],
                },
                "matching_result": {
                    "global_score": 81,
                    "matched_skills": ["Python"],
                    "criteria_scores": {"experience": 80},
                },
                "final_report": {"conclusion": "PRIVATE-REPORT-CONCLUSION"},
            },
        } if requested_user_id == user_id else None,
    )

    response = client.get(
        "/api/candidate/applications/42/results",
        headers=auth(token),
    )

    assert response.status_code == 200
    payload = response.json()
    serialized = json.dumps(payload)
    assert payload["results"]["matching_result"]["global_score"] == 81
    assert "PRIVATE-CV-NAME" not in serialized
    assert "PRIVATE-CIN" not in serialized
    assert "PRIVATE-DOCUMENT-DATA" not in serialized
    assert "PRIVATE-REPORT-CONCLUSION" not in serialized


def test_private_candidate_documents_require_owner_and_stay_under_storage(
    client,
    candidate_token,
    admin_token,
    tmp_path,
):
    user_id, token = candidate_token
    _, admin_access_token = admin_token
    document = api.DOCUMENT_DIR / "synthetic-cin.pdf"
    document.write_bytes(b"%PDF-1.4 synthetic")
    database.upsert_candidate_document(user_id, "cin", document, "cin.pdf")

    response = client.get(
        "/api/candidate/documents/cin",
        headers=auth(token),
    )
    assert response.status_code == 200
    assert response.headers["cache-control"] == "private, no-store"
    assert response.content == b"%PDF-1.4 synthetic"

    assert client.get("/api/candidate/documents/cin").status_code == 401
    assert client.get(
        "/api/candidate/documents/cin",
        headers=auth(admin_access_token),
    ).status_code == 403

    outside_file = tmp_path.parent / "outside.pdf"
    outside_file.write_bytes(b"%PDF-1.4 outside")
    database.upsert_candidate_document(user_id, "diploma_bac2", outside_file, "outside.pdf")
    assert client.get(
        "/api/candidate/documents/diploma_bac2",
        headers=auth(token),
    ).status_code == 404

    cv = api.CV_DIR / "synthetic-cv.pdf"
    cv.write_bytes(b"%PDF-1.4 synthetic cv")
    application_id = database.create_application(
        candidate_name="Candidate Example",
        candidate_email="candidate@example.test",
        job_title="Data Analyst",
        job_requirements={},
        cv_path=cv,
        documents_paths=[document],
        user_id=user_id,
    )
    assert client.get(
        f"/api/candidate/applications/{application_id}/documents/cv",
        headers=auth(token),
    ).status_code == 200
    other_user_id = database.create_user(
        "Other Candidate",
        "other@example.test",
        "unused-test-password-hash",
        "candidate",
    )
    another_candidate_token = api.create_access_token(other_user_id, "candidate")
    assert client.get(
        f"/api/candidate/applications/{application_id}/documents/cv",
        headers=auth(another_candidate_token),
    ).status_code == 404
    admin_documents = client.get(
        f"/api/admin/applications/{application_id}/documents",
        headers=auth(admin_access_token),
    )
    assert admin_documents.status_code == 200
    assert {item["type"] for item in admin_documents.json()["documents"]} == {"cv", "cin"}


def test_candidate_profile_saves_education_for_each_required_level(client, candidate_token):
    _, token = candidate_token
    education = [
        {
            "level": "Bac+2",
            "institution": "Institut Atlas",
            "diploma": "Technicien spécialisé",
            "graduation_year": 2019,
        },
        {
            "level": "Bac+3",
            "institution": "Université Atlas",
            "diploma": "Licence en informatique",
            "graduation_year": 2020,
        },
        {
            "level": "Bac+5",
            "institution": "École Horizon",
            "diploma": "Master en data science",
            "graduation_year": 2022,
        },
    ]
    response = client.put(
        "/api/candidate/profile",
        headers=auth(token),
        data={
            "first_name": "Candidate",
            "last_name": "Example",
            "phone": "+212600000000",
            "birth_date": "1998-01-01",
            "gender": "Non renseigné",
            "city": "Rabat",
            "address": "",
            "nationality": "Marocaine",
            "education_level": "Bac+5",
            "education_details": json.dumps(education),
        },
        files=[
            ("diploma_bac2", ("bac2.pdf", b"%PDF-1.4 bac2", "application/pdf")),
            ("diploma_licence", ("licence.pdf", b"%PDF-1.4 licence", "application/pdf")),
            ("diploma_master", ("master.pdf", b"%PDF-1.4 master", "application/pdf")),
            ("cin", ("cin.pdf", b"%PDF-1.4 cin", "application/pdf")),
        ],
    )

    assert response.status_code == 200
    profile = response.json()["profile"]
    assert profile["education_details"] == education
    assert profile["institution"] == "École Horizon"
    assert profile["specialty"] == "Master en data science"


def test_candidate_profile_rejects_missing_intermediate_education(client, candidate_token):
    _, token = candidate_token
    response = client.put(
        "/api/candidate/profile",
        headers=auth(token),
        data={
            "first_name": "Candidate",
            "last_name": "Example",
            "phone": "+212600000000",
            "birth_date": "1998-01-01",
            "gender": "Non renseigné",
            "city": "Rabat",
            "address": "",
            "nationality": "Marocaine",
            "education_level": "Bac+5",
            "education_details": json.dumps([
                {
                    "level": "Bac+2",
                    "institution": "Institut Atlas",
                    "diploma": "Technicien spécialisé",
                    "graduation_year": 2019,
                },
                {
                    "level": "Bac+5",
                    "institution": "École Horizon",
                    "diploma": "Master en data science",
                    "graduation_year": 2022,
                },
            ]),
        },
    )

    assert response.status_code == 422
    assert "chaque niveau" in response.json()["detail"].lower()


def test_legacy_candidate_profile_keeps_its_education_visible(candidate_token):
    user_id, _ = candidate_token
    profile = database.save_candidate_profile(user_id, {
        "first_name": "Candidate",
        "last_name": "Example",
        "phone": "+212600000000",
        "birth_date": "1998-01-01",
        "gender": "Non renseigné",
        "city": "Rabat",
        "address": "",
        "nationality": "Marocaine",
        "education_level": "Bac+3",
        "institution": "Université Atlas",
        "specialty": "Licence en informatique",
        "graduation_year": 2021,
    })

    assert profile["education_details"] == [{
        "level": "Bac+3",
        "institution": "Université Atlas",
        "diploma": "Licence en informatique",
        "graduation_year": 2021,
    }]


def test_admin_can_create_publish_and_close_job(client, admin_token):
    _, token = admin_token

    created = client.post(
        "/api/admin/jobs",
        headers=auth(token),
        json={
            "title": "Data Analyst",
            "description": "Analyse des données",
            "required_skills": ["Python", "SQL"],
            "location": "Casablanca",
        },
    )
    assert created.status_code == 200
    job_id = created.json()["job_id"]
    assert created.json()["status"] == "draft"
    assert client.get("/api/jobs").json() == []

    published = client.patch(
        f"/api/admin/jobs/{job_id}",
        headers=auth(token),
        json={"status": "published"},
    )
    assert published.status_code == 200
    public_jobs = client.get("/api/jobs").json()
    assert len(public_jobs) == 1
    assert public_jobs[0]["required_skills"] == ["Python", "SQL"]
    assert public_jobs[0]["location"] == "Casablanca"

    closed = client.patch(
        f"/api/admin/jobs/{job_id}",
        headers=auth(token),
        json={"status": "closed"},
    )
    assert closed.status_code == 200
    assert client.get("/api/jobs").json() == []


@pytest.mark.parametrize(
    ("pipeline_error", "expected_status"),
    [(None, "completed"), (RuntimeError("synthetic pipeline failure"), "failed")],
)
def test_application_processing_runs_in_background_and_persists_result(
    client,
    admin_token,
    monkeypatch,
    pipeline_error,
    expected_status,
):
    _, token = admin_token
    application_id = database.create_application(
        candidate_name="Candidate Example",
        candidate_email="candidate@example.test",
        job_title="Data Analyst",
        job_requirements={"job_title": "Data Analyst"},
        cv_path="C:/synthetic/cv.pdf",
        documents_paths=[],
        user_id=None,
    )

    def run_pipeline(_application):
        if pipeline_error:
            raise pipeline_error
        return {"matching_result": {"global_score": 90}}

    monkeypatch.setattr(api, "run_all_agents", run_pipeline)
    response = client.post(
        f"/api/admin/applications/{application_id}/process",
        headers=auth(token),
    )

    assert response.status_code == 202
    assert response.json()["status"] == "processing"
    saved = database.get_application(application_id)
    assert saved["status"] == expected_status
    if expected_status == "completed":
        assert json.loads(saved["results"])["matching_result"]["global_score"] == 90
    else:
        assert "synthetic pipeline failure" in saved["error"]
        assert client.post(
            f"/api/admin/applications/{application_id}/process",
            headers=auth(token),
        ).status_code == 202
        assert database.get_application(application_id)["status"] == "failed"


def test_processing_claim_is_atomic():
    application_id = database.create_application(
        candidate_name="Candidate Example",
        candidate_email="candidate@example.test",
        job_title="Data Analyst",
        job_requirements={},
        cv_path="C:/synthetic/cv.pdf",
        documents_paths=[],
        user_id=None,
    )

    assert database.claim_application_for_processing(application_id) is True
    assert database.claim_application_for_processing(application_id) is False
    assert database.get_application(application_id)["status"] == "processing"


def test_existing_jobs_table_gets_default_published_status(tmp_path, monkeypatch):
    legacy_database = tmp_path / "legacy.sqlite"
    with sqlite3.connect(legacy_database) as connection:
        connection.execute("""
            CREATE TABLE jobs (
                id INTEGER PRIMARY KEY,
                title TEXT NOT NULL,
                description TEXT,
                requirements TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        connection.execute(
            "INSERT INTO jobs (title, requirements) VALUES (?, ?)",
            ("Legacy job", "{}"),
        )

    monkeypatch.setattr(database, "DB_PATH", legacy_database)
    database.init_db()

    public_jobs = database.get_public_jobs()
    assert len(public_jobs) == 1
    assert public_jobs[0]["status"] == "published"
