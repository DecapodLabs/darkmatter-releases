#!/usr/bin/env python3
"""Reproducible local qualification harness for packaged Darkmatter releases.

Verifies exact published archive checksums, bundled component provenance in a clean
environment, read-only observation boundaries, truthful local/air-gap/empty-inventory
connection posture, voice/text contextual dispatch, selection-context guards, and served
frontend asset hygiene against 100% synthetic local Git fixtures.

Scope note: This harness qualifies local loopback CLI/API/bundle behavior on macOS
Apple Silicon only. It does NOT establish hosted Cloud parity, live microphone speech
capture, or interactive native AppKit WebView UI acceptance.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import signal
import socket
import subprocess
import sys
import tarfile
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

RELEASE_BASE_URL = "https://github.com/DecapodLabs/darkmatter-releases/releases/download"
FIXED_GIT_TS = "2026-12-20T00:00:00Z"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def pick_loopback_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def http_request(
    url: str,
    method: str = "GET",
    headers: dict[str, str] | None = None,
    body: dict[str, Any] | None = None,
    timeout: float = 15.0,
) -> tuple[int, Any]:
    raw_body = json.dumps(body).encode("utf-8") if body is not None else None
    req_headers = {"Accept": "application/json"}
    if raw_body is not None:
        req_headers["Content-Type"] = "application/json"
    if headers:
        req_headers.update(headers)
    req = urllib.request.Request(url, data=raw_body, headers=req_headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            text = resp.read().decode("utf-8", errors="replace")
            try:
                return resp.status, json.loads(text)
            except json.JSONDecodeError:
                return resp.status, text
    except urllib.error.HTTPError as err:
        text = err.read().decode("utf-8", errors="replace")
        try:
            return err.code, json.loads(text)
        except json.JSONDecodeError:
            return err.code, text


def wait_for_health(port: int, proc: subprocess.Popen[str], timeout: float = 15.0) -> dict[str, Any]:
    url = f"http://127.0.0.1:{port}/api/v1/health"
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if proc.poll() is not None:
            stderr = proc.stderr.read() if proc.stderr else ""
            raise RuntimeError(f"darkmatter exited early with code {proc.returncode}: {stderr}")
        try:
            status, payload = http_request(url, timeout=2.0)
            if status == 200 and isinstance(payload, dict):
                return payload
        except Exception:
            pass
        time.sleep(0.15)
    raise RuntimeError(f"timed out waiting for {url}")


def stop_server(proc: subprocess.Popen[str]) -> int:
    if proc.poll() is None:
        proc.send_signal(signal.SIGTERM)
        return proc.wait(timeout=10)
    return int(proc.returncode or 0)


def create_synthetic_repo(repo_dir: Path, name: str, rel_file: str, content: str) -> str:
    repo_dir.mkdir(parents=True, exist_ok=True)
    target = repo_dir / rel_file
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")
    git_env = {
        "PATH": "/usr/bin:/bin",
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_CONFIG_GLOBAL": "/dev/null",
        "GIT_AUTHOR_NAME": "Synthetic Fixture Author",
        "GIT_AUTHOR_EMAIL": "fixture@synthetic.invalid",
        "GIT_COMMITTER_NAME": "Synthetic Fixture Author",
        "GIT_COMMITTER_EMAIL": "fixture@synthetic.invalid",
        "GIT_AUTHOR_DATE": FIXED_GIT_TS,
        "GIT_COMMITTER_DATE": FIXED_GIT_TS,
    }
    subprocess.run(["git", "init", "-b", "main"], cwd=repo_dir, env=git_env, check=True, stdout=subprocess.DEVNULL)
    subprocess.run(["git", "add", "."], cwd=repo_dir, env=git_env, check=True, stdout=subprocess.DEVNULL)
    subprocess.run(["git", "commit", "-m", f"init {name}"], cwd=repo_dir, env=git_env, check=True, stdout=subprocess.DEVNULL)
    return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=repo_dir, env=git_env, text=True).strip()


def git_porcelain(repo_dir: Path) -> str:
    return subprocess.check_output(
        ["git", "status", "--porcelain"],
        cwd=repo_dir,
        env={"PATH": "/usr/bin:/bin", "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": "/dev/null"},
        text=True,
    )


def download_release_assets(version: str, dest: Path) -> tuple[Path, Path, Path]:
    tag = f"v{version}"
    archive_name = f"darkmatter_{version}_darwin_arm64.tar.gz"
    paths = []
    for filename in (archive_name, "SHA256SUMS", "release-manifest.json"):
        url = f"{RELEASE_BASE_URL}/{tag}/{filename}"
        out_path = dest / filename
        with urllib.request.urlopen(url, timeout=60) as resp, out_path.open("wb") as fh:
            shutil.copyfileobj(resp, fh)
        paths.append(out_path)
    return paths[0], paths[1], paths[2]


def inspect_codesign(path: Path) -> dict[str, str]:
    proc = subprocess.run(
        ["codesign", "-dv", "--verbose=2", str(path)],
        env={"PATH": "/usr/bin:/bin"},
        capture_output=True,
        text=True,
    )
    info: dict[str, str] = {"exit_code": str(proc.returncode)}
    for line in (proc.stderr + "\n" + proc.stdout).splitlines():
        for key in ("Identifier", "Format", "Signature", "TeamIdentifier"):
            if line.startswith(f"{key}="):
                info[key] = line.split("=", 1)[1].strip()
    return info


def assert_eq(checks: list[dict[str, Any]], name: str, actual: Any, expected: Any) -> None:
    passed = actual == expected
    checks.append({"check": name, "passed": passed, "actual": actual, "expected": expected})
    if not passed:
        raise AssertionError(f"check '{name}' failed: actual={actual!r}, expected={expected!r}")


def assert_true(checks: list[dict[str, Any]], name: str, condition: bool, detail: Any = None) -> None:
    checks.append({"check": name, "passed": bool(condition), "detail": detail})
    if not condition:
        raise AssertionError(f"check '{name}' failed: {detail!r}")


def qualify(version: str, assets_dir: Path | None) -> dict[str, Any]:
    checks: list[dict[str, Any]] = []
    with tempfile.TemporaryDirectory(prefix="darkmatter-qual-") as tmp_str:
        tmp = Path(tmp_str)
        if assets_dir is not None:
            archive_path = assets_dir / f"darkmatter_{version}_darwin_arm64.tar.gz"
            checksums_path = assets_dir / "SHA256SUMS"
            manifest_path = assets_dir / "release-manifest.json"
            for p in (archive_path, checksums_path, manifest_path):
                if not p.is_file():
                    raise FileNotFoundError(f"required release asset missing: {p}")
        else:
            dl_dir = tmp / "download"
            dl_dir.mkdir()
            archive_path, checksums_path, manifest_path = download_release_assets(version, dl_dir)

        # 1. Provenance & SHA-256 checksums
        archive_sha = sha256_file(archive_path)
        checksums_sha = sha256_file(checksums_path)
        manifest_sha = sha256_file(manifest_path)
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))

        checksum_lines = [ln.strip() for ln in checksums_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
        checksum_map = {parts[1]: parts[0] for ln in checksum_lines for parts in [ln.split(None, 1)]}
        assert_eq(checks, "sha256sums_matches_archive", checksum_map.get(archive_path.name), archive_sha)
        assert_eq(checks, "manifest_matches_archive_sha256", manifest["archive"]["sha256"], archive_sha)
        assert_eq(checks, "manifest_version", manifest["version"], version)
        assert_eq(checks, "manifest_schema_version", manifest["schema_version"], "darkmatter.release.v1")

        # 2. Extract archive & inspect binary-only inventory + codesign
        extracted = tmp / "extracted"
        extracted.mkdir()
        with tarfile.open(archive_path, "r:gz") as tf:
            members = sorted(m.name for m in tf.getmembers())
            tf.extractall(extracted)

        required_members = {
            "darkmatter",
            "Darkmatter.app/Contents/MacOS/DarkmatterDesktop",
            "THIRD_PARTY_NOTICES.md",
            "LICENSE",
        }
        assert_true(
            checks,
            "archive_required_members_present",
            required_members.issubset(set(members)),
            {"missing": sorted(required_members - set(members))},
        )
        assert_true(
            checks,
            "archive_zero_sourcemap_or_source_files",
            not any(m.endswith((".map", ".go", ".rs", ".ts", ".env")) for m in members),
            {"member_count": len(members)},
        )

        dm_bin = extracted / "darkmatter"
        desktop_bin = extracted / "Darkmatter.app/Contents/MacOS/DarkmatterDesktop"
        notices_file = extracted / "THIRD_PARTY_NOTICES.md"
        license_file = extracted / "LICENSE"

        extracted_hashes = {
            "darkmatter": sha256_file(dm_bin),
            "Darkmatter.app/Contents/MacOS/DarkmatterDesktop": sha256_file(desktop_bin),
            "THIRD_PARTY_NOTICES.md": sha256_file(notices_file),
            "LICENSE": sha256_file(license_file),
        }
        signing = {
            "darkmatter": inspect_codesign(dm_bin),
            "Darkmatter.app": inspect_codesign(extracted / "Darkmatter.app"),
        }

        # 3. Clean-environment version & components manifest verification
        clean_home = tmp / "clean_home"
        clean_home.mkdir()
        clean_env = {"HOME": str(clean_home), "PATH": "/usr/bin:/bin"}

        ver_out = subprocess.run([str(dm_bin), "--version"], env=clean_env, capture_output=True, text=True, check=True)
        assert_true(checks, "cli_version_matches", f"darkmatter {version}" in ver_out.stdout, ver_out.stdout.strip())

        comp_out = subprocess.run([str(dm_bin), "components", "--json"], env=clean_env, capture_output=True, text=True, check=True)
        comp = json.loads(comp_out.stdout)
        assert_eq(checks, "components_schema_version", comp["schema_version"], "darkmatter.bundle.v1")
        assert_eq(checks, "components_bundled", comp["bundled"], True)
        assert_eq(checks, "components_manifest_digest_matches_release", comp["manifest_digest"], manifest["bundle_manifest_digest"])
        assert_eq(checks, "components_notices_sha256_matches_extracted", comp["notices_sha256"], extracted_hashes["THIRD_PARTY_NOTICES.md"])
        assert_eq(checks, "external_agent_auto_substitute_disabled", comp["external_agent_handoff"]["auto_substitute_path"], False)

        bundled_summary: dict[str, Any] = {}
        for cname, version_args in (("pincher", ["--version"]), ("amnion", ["--version"]), ("decapod", ["system", "version"])):
            cinfo = comp["components"][cname]
            m_cinfo = manifest["components"][cname]
            cpath = Path(cinfo["path"])
            disk_sha = sha256_file(cpath)
            assert_eq(checks, f"component_{cname}_available", cinfo["available"], True)
            assert_eq(checks, f"component_{cname}_verified", cinfo["verified"], True)
            assert_eq(checks, f"component_{cname}_sha256_matches_manifest", cinfo["sha256"], m_cinfo["sha256"])
            assert_eq(checks, f"component_{cname}_sha256_matches_disk", disk_sha, m_cinfo["sha256"])
            run_ver = subprocess.run([str(cpath), *version_args], env={"PATH": "/usr/bin:/bin"}, capture_output=True, text=True, check=True)
            bundled_summary[cname] = {
                "version": cinfo["version"],
                "commit": cinfo["commit"],
                "sha256": disk_sha,
                "license": cinfo["license"],
                "embedded_decapod": cinfo.get("embedded_decapod"),
                "cli_output": run_ver.stdout.strip(),
            }

        # 4. Create 100% synthetic disposable multi-repo Git fixtures (colliding relative path)
        estate_dir = tmp / "estate"
        alpha_dir = estate_dir / "alpha-payments"
        beta_dir = estate_dir / "beta-ledger"
        alpha_sha = create_synthetic_repo(
            alpha_dir,
            "alpha-payments",
            "src/provider/adapter.rs",
            "// synthetic alpha fixture\npub const PROVIDER: &str = \"legacy-pay-v1\";\n",
        )
        beta_sha = create_synthetic_repo(
            beta_dir,
            "beta-ledger",
            "src/provider/adapter.rs",
            "// synthetic beta fixture\npub const PROVIDER: &str = \"legacy-pay-v1\";\n",
        )

        # 5. Read-only CLI export-projection check (zero mutation)
        proj_out = subprocess.run(
            [str(dm_bin), "-export-projection", "-repo", str(alpha_dir)],
            env=clean_env,
            capture_output=True,
            text=True,
            check=True,
        )
        proj = json.loads(proj_out.stdout)
        assert_eq(checks, "export_projection_schema", proj["schema_version"], "darkmatter.structural_projection.bundle.v1")
        assert_eq(checks, "export_projection_commit_sha", proj["commit_sha"], alpha_sha)
        assert_eq(checks, "export_projection_zero_mutation", git_porcelain(alpha_dir), "")

        # 6. Strict -read-only loopback mode check
        ro_home = tmp / "home_readonly"
        ro_home.mkdir()
        ro_port = pick_loopback_port()
        ro_proc = subprocess.Popen(
            [str(dm_bin), "-no-open", "-port", str(ro_port), "-repos", str(alpha_dir), "-read-only"],
            env={"HOME": str(ro_home), "PATH": "/usr/bin:/bin"},
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            text=True,
        )
        try:
            ro_health = wait_for_health(ro_port, ro_proc)
            assert_eq(checks, "readonly_health_amnion_disabled", ro_health["amnion_enabled"], False)
            assert_eq(checks, "readonly_health_components_disabled", ro_health["components_mode"], "disabled")
            ro_sess_status, _ = http_request(f"http://127.0.0.1:{ro_port}/api/amnion/v1/session")
            assert_eq(checks, "readonly_amnion_session_404", ro_sess_status, 404)
            assert_eq(checks, "readonly_zero_repo_mutation", git_porcelain(alpha_dir), "")
        finally:
            assert_eq(checks, "readonly_sigterm_clean_exit", stop_server(ro_proc), 0)

        # 7. Sovereign Air-Gap + Empty Inventory posture check
        empty_scan = tmp / "empty_scan"
        empty_scan.mkdir()
        ag_home = tmp / "home_airgap"
        ag_home.mkdir()
        ag_port = pick_loopback_port()
        ag_proc = subprocess.Popen(
            [
                str(dm_bin),
                "-no-open",
                "-port",
                str(ag_port),
                "-scan",
                str(empty_scan),
                "-air-gap",
                "-sovereign-region",
                "local-isolated",
            ],
            env={"HOME": str(ag_home), "PATH": "/usr/bin:/bin"},
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            text=True,
        )
        try:
            ag_health = wait_for_health(ag_port, ag_proc)
            assert_eq(checks, "airgap_enforced", ag_health["air_gap_enforced"], True)
            assert_eq(checks, "airgap_cloud_connect_disabled", ag_health["cloud_connect_enabled"], False)
            assert_eq(checks, "empty_inventory_discovery_status", ag_health["discovery"]["status"], "empty")
            assert_eq(checks, "empty_inventory_auto_initialize_false", ag_health["discovery"]["recovery"]["auto_initialize"], False)
            assert_eq(checks, "empty_inventory_auto_upload_false", ag_health["discovery"]["recovery"]["auto_upload"], False)

            ag_cloud_status, ag_cloud_body = http_request(f"http://127.0.0.1:{ag_port}/api/v1/cloud/status")
            assert_eq(checks, "airgap_cloud_status_403", ag_cloud_status, 403)
            assert_eq(checks, "airgap_cloud_error_code", ag_cloud_body.get("error"), "unsupported_in_air_gap")

            _, ag_sess = http_request(f"http://127.0.0.1:{ag_port}/api/amnion/v1/session")
            ag_hdrs = {"X-Amnion-Token": ag_sess["token"]}
            emp_status, emp_body = http_request(
                f"http://127.0.0.1:{ag_port}/api/amnion/v1/dispatch",
                method="POST",
                headers=ag_hdrs,
                body={"repo": "", "source": "voice", "prompt": "List my repositories"},
            )
            assert_eq(checks, "empty_inventory_voice_dispatch_202", emp_status, 202)
            assert_eq(checks, "empty_inventory_dispatch_offline", emp_body["status"], "offline")
            assert_eq(checks, "empty_inventory_outcome_kind", emp_body["outcome_kind"], "empty_inventory")
            assert_eq(checks, "empty_inventory_pincher_not_connected", emp_body["pincher_connected"], False)
        finally:
            assert_eq(checks, "airgap_sigterm_clean_exit", stop_server(ag_proc), 0)

        # 8. Live local contextual interaction (voice + text, selection context, guards, asset hygiene)
        live_home = tmp / "home_live"
        live_home.mkdir()
        live_port = pick_loopback_port()
        live_proc = subprocess.Popen(
            [str(dm_bin), "-no-open", "-port", str(live_port), "-repos", f"{alpha_dir},{beta_dir}"],
            env={"HOME": str(live_home), "PATH": "/usr/bin:/bin"},
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            text=True,
        )
        observed_dispatch_notes: dict[str, Any] = {}
        try:
            live_health = wait_for_health(live_port, live_proc)
            assert_eq(checks, "live_health_version", live_health["version"], version)
            assert_eq(checks, "live_health_amnion_enabled", live_health["amnion_enabled"], True)
            assert_eq(checks, "live_health_discovered_count", live_health["discovery"]["discovered_count"], 2)

            # Truthful unauthenticated local Cloud posture
            cloud_status, cloud_body = http_request(f"http://127.0.0.1:{live_port}/api/v1/cloud/status")
            assert_eq(checks, "local_cloud_status_200", cloud_status, 200)
            assert_eq(checks, "local_cloud_unauthenticated", cloud_body["authenticated"], False)
            assert_eq(checks, "local_cloud_no_account_session", cloud_body["account_session"], False)
            assert_eq(checks, "local_cloud_repo_backend_local", cloud_body["repo_backend"], "local")
            assert_eq(checks, "local_cloud_repo_backend_is_cloud_false", cloud_body["repo_backend_is_cloud"], False)
            assert_eq(checks, "local_cloud_enrolled_repos_empty", cloud_body["enrolled_repos"], [])

            # Resolve canonical repository IDs
            _, repos_resp = http_request(f"http://127.0.0.1:{live_port}/api/v1/repositories")
            repo_map = {r["name"]: r["id"] for r in repos_resp["repositories"]}
            alpha_id = repo_map["alpha-payments"]
            beta_id = repo_map["beta-ledger"]

            # Session token boundary check
            no_tok_status, no_tok_body = http_request(f"http://127.0.0.1:{live_port}/api/amnion/v1/status")
            assert_eq(checks, "amnion_status_requires_token_401", no_tok_status, 401)
            assert_eq(checks, "amnion_status_requires_token_code", no_tok_body.get("error"), "unauthorized")

            sess_status, sess_body = http_request(f"http://127.0.0.1:{live_port}/api/amnion/v1/session")
            assert_eq(checks, "amnion_session_200", sess_status, 200)
            assert_eq(checks, "amnion_session_protocol", sess_body["protocol"], "darkmatter.amnion.v1")
            assert_eq(checks, "amnion_session_scoped", sess_body["scoped"], True)
            hdrs = {"X-Amnion-Token": sess_body["token"]}

            st_code, amnion_st = http_request(f"http://127.0.0.1:{live_port}/api/amnion/v1/status", headers=hdrs)
            assert_eq(checks, "amnion_status_200", st_code, 200)
            assert_eq(checks, "amnion_status_available", amnion_st["available"], True)
            assert_eq(checks, "amnion_pincher_healthy", amnion_st["pincher"]["healthy"], True)
            assert_eq(checks, "amnion_provider_unconfigured_truthful", amnion_st["provider"]["configured"], False)

            # Fail-closed repository allowlist checks (bare display name & unauthorized repo)
            bare_st, bare_body = http_request(
                f"http://127.0.0.1:{live_port}/api/amnion/v1/dispatch",
                method="POST",
                headers=hdrs,
                body={"repo": "alpha-payments", "source": "text", "prompt": "Use bare display name"},
            )
            assert_eq(checks, "dispatch_bare_name_rejected_404", bare_st, 404)
            assert_eq(checks, "dispatch_bare_name_error_code", bare_body.get("error"), "repo_not_found")

            unauth_st, unauth_body = http_request(
                f"http://127.0.0.1:{live_port}/api/amnion/v1/dispatch",
                method="POST",
                headers=hdrs,
                body={"repo": "vault-restricted", "source": "voice", "prompt": "Mutate unauthorized repo"},
            )
            assert_eq(checks, "dispatch_unauthorized_repo_rejected_404", unauth_st, 404)
            assert_eq(checks, "dispatch_unauthorized_repo_error_code", unauth_body.get("error"), "repo_not_found")

            # Estate/org VOICE dispatch without loaded repository -> real bundled Pincher clarification!
            org_st, org_body = http_request(
                f"http://127.0.0.1:{live_port}/api/amnion/v1/dispatch",
                method="POST",
                headers=hdrs,
                body={
                    "repo": "",
                    "source": "voice",
                    "prompt": "Eliminate dependency on legacy-pay-v1 across authorized repositories",
                    "spatial_context": {"org": "meridian-platform", "scale": "org"},
                    "pinned_context": [{"kind": "org", "id": "org:meridian-platform"}],
                },
            )
            assert_eq(checks, "org_voice_dispatch_202", org_st, 202)
            assert_eq(checks, "org_voice_initial_submitted_no_fake_ack", org_body["status"], "submitted")
            assert_eq(checks, "org_voice_selected_repo_false", org_body["selected_repo"], False)
            assert_eq(checks, "org_voice_scope_granularity_org", org_body["scope_granularity"], "org")
            assert_eq(checks, "org_voice_thread_index_0", org_body["intent"]["thread_index"], 0)
            assert_eq(checks, "org_voice_authorized_inventory_count", len(org_body["authorized_inventory"]), 2)
            org_intent_id = org_body["intent"]["id"]

            org_final: dict[str, Any] | None = None
            for _ in range(25):
                time.sleep(0.25)
                _, stashed = http_request(f"http://127.0.0.1:{live_port}/api/amnion/v1/stashed", headers=hdrs)
                matches = [it for it in stashed.get("items", []) if it.get("id") == org_intent_id]
                if matches and matches[0].get("state") != "submitted":
                    org_final = matches[0]
                    break
            assert_true(checks, "org_voice_pincher_clarification_received", org_final is not None, org_final)
            assert_eq(checks, "org_voice_pincher_state_question", org_final["state"], "question")
            assert_eq(checks, "org_voice_pincher_outcome_clarification", org_final["outcome_kind"], "clarification")
            assert_true(
                checks,
                "org_voice_pincher_question_names_both_repos",
                "alpha-payments" in (org_final.get("question") or "") and "beta-ledger" in (org_final.get("question") or ""),
                org_final.get("question"),
            )
            observed_dispatch_notes["org_voice_clarification_question"] = org_final.get("question")

            # Selection-context read-only guards on /api/amnion/v1/intents (before any repo mutation)
            hyp_st, hyp_body = http_request(
                f"http://127.0.0.1:{live_port}/api/amnion/v1/intents",
                method="POST",
                headers=hdrs,
                body={
                    "repo": alpha_id,
                    "mode": "read_only",
                    "prompt": "Inspect hypothetical boundary",
                    "selection_context": {"hypothetical_boundary": True},
                },
            )
            assert_eq(checks, "intents_hypothetical_guard_409", hyp_st, 409)
            assert_eq(checks, "intents_hypothetical_guard_code", hyp_body.get("error"), "hypothetical_context_unavailable")

            hist_st, hist_body = http_request(
                f"http://127.0.0.1:{live_port}/api/amnion/v1/intents",
                method="POST",
                headers=hdrs,
                body={
                    "repo": alpha_id,
                    "mode": "read_only",
                    "prompt": "Inspect historical revision",
                    "selection_context": {"accepted_rev": "1111111111111111111111111111111111111111"},
                },
            )
            assert_eq(checks, "intents_historical_guard_409", hist_st, 409)
            assert_eq(checks, "intents_historical_guard_code", hist_body.get("error"), "historical_context_unavailable")

            plain_st, plain_body = http_request(
                f"http://127.0.0.1:{live_port}/api/amnion/v1/intents",
                method="POST",
                headers=hdrs,
                body={
                    "repo": beta_id,
                    "mode": "read_only",
                    "prompt": "Inspect uninitialized repo",
                    "selection_context": {"accepted_rev": "HEAD"},
                },
            )
            assert_eq(checks, "intents_uninitialized_repo_guard_409", plain_st, 409)
            assert_eq(checks, "intents_uninitialized_repo_guard_code", plain_body.get("error"), "local_setup_required")

            # Repo (text), Component (voice), Line (text), and Multi-pinned (voice) selection context checks
            repo_st, repo_body = http_request(
                f"http://127.0.0.1:{live_port}/api/amnion/v1/dispatch",
                method="POST",
                headers=hdrs,
                body={
                    "repo": alpha_id,
                    "source": "text",
                    "prompt": "Make alpha-payments resilient to network partitions",
                    "spatial_context": {"repo": alpha_id, "revision": alpha_sha},
                },
            )
            assert_eq(checks, "repo_text_dispatch_202", repo_st, 202)
            assert_eq(checks, "repo_text_scope_granularity", repo_body["scope_granularity"], "repo")
            assert_eq(checks, "repo_text_selected_repo_true", repo_body["selected_repo"], True)
            assert_eq(checks, "repo_text_todo_cardinality_create_new", repo_body["intent"]["todo_cardinality"], "create_new")

            comp_st, comp_body = http_request(
                f"http://127.0.0.1:{live_port}/api/amnion/v1/dispatch",
                method="POST",
                headers=hdrs,
                body={
                    "repo": alpha_id,
                    "source": "voice",
                    "prompt": "Why does provider-adapter keep failing?",
                    "spatial_context": {"repo": alpha_id, "revision": alpha_sha, "component": "provider-adapter", "path": "src/provider/adapter.rs"},
                    "pinned_context": [{"kind": "component", "repo": alpha_id, "component": "provider-adapter"}],
                },
            )
            assert_eq(checks, "component_voice_dispatch_202", comp_st, 202)
            assert_eq(checks, "component_voice_scope_granularity", comp_body["scope_granularity"], "component")
            assert_eq(checks, "component_voice_source_voice", comp_body["intent"]["source"], "voice")
            assert_eq(checks, "component_voice_pinned_count", len(comp_body["intent"]["pinned_context"]), 1)

            line_st, line_body = http_request(
                f"http://127.0.0.1:{live_port}/api/amnion/v1/dispatch",
                method="POST",
                headers=hdrs,
                body={
                    "repo": alpha_id,
                    "source": "text",
                    "prompt": "Fix regression on line 2",
                    "spatial_context": {"repo": alpha_id, "revision": alpha_sha, "path": "src/provider/adapter.rs", "line": 2},
                    "pinned_context": [{"kind": "line", "repo": alpha_id, "revision": alpha_sha, "path": "src/provider/adapter.rs", "line": 2}],
                    "submitted_context": {"repo": alpha_id, "revision": alpha_sha, "path": "src/provider/adapter.rs", "line": 2, "immutable_snapshot": True},
                    "todo_ids": ["todo_alpha_001"],
                },
            )
            assert_eq(checks, "line_text_dispatch_202", line_st, 202)
            assert_eq(checks, "line_text_scope_granularity", line_body["scope_granularity"], "line")
            assert_eq(checks, "line_text_todo_cardinality_attach", line_body["intent"]["todo_cardinality"], "attach_existing")
            assert_eq(checks, "line_text_submitted_context_preserved", line_body["intent"]["submitted_context"]["immutable_snapshot"], True)
            line_intent_id = line_body["intent"]["id"]

            multi_st, multi_body = http_request(
                f"http://127.0.0.1:{live_port}/api/amnion/v1/dispatch",
                method="POST",
                headers=hdrs,
                body={
                    "repo": "",
                    "source": "voice",
                    "prompt": "Coordinate adapter update across pinned files",
                    "pinned_context": [
                        {"kind": "file", "repo": alpha_id, "path": "src/provider/adapter.rs"},
                        {"kind": "file", "repo": beta_id, "path": "src/provider/adapter.rs"},
                    ],
                    "todo_ids": ["todo_alpha_001", "todo_beta_001"],
                },
            )
            assert_eq(checks, "multi_pinned_voice_dispatch_202", multi_st, 202)
            assert_eq(checks, "multi_pinned_scope_granularity_multi", multi_body["scope_granularity"], "multi")
            assert_eq(checks, "multi_pinned_todo_cardinality_fan_out", multi_body["intent"]["todo_cardinality"], "fan_out_many")

            # Observe real async Pincher result for unconfigured-provider repo-scoped dispatch (no fake ack)
            line_final: dict[str, Any] | None = None
            for _ in range(30):
                time.sleep(0.25)
                _, stashed = http_request(f"http://127.0.0.1:{live_port}/api/amnion/v1/stashed?repo={alpha_id}", headers=hdrs)
                matches = [it for it in stashed.get("items", []) if it.get("id") == line_intent_id]
                if matches and matches[0].get("state") != "submitted":
                    line_final = matches[0]
                    break
            assert_true(checks, "unconfigured_provider_repo_dispatch_no_fake_ack", line_final is not None and line_final.get("state") in ("failed", "question", "blocked"), line_final)
            observed_dispatch_notes["unconfigured_provider_repo_dispatch"] = {
                "state": line_final.get("state") if line_final else None,
                "summary": line_final.get("summary") if line_final else None,
                "alpha_decapod_initialized_after_repo_dispatch": (alpha_dir / ".decapod").exists(),
                "beta_untouched_after_dispatch": git_porcelain(beta_dir) == "",
            }
            assert_eq(checks, "untargeted_beta_repo_untouched", git_porcelain(beta_dir), "")

            # Served frontend ES module graph hygiene audit
            idx_st, html = http_request(f"http://127.0.0.1:{live_port}/", headers={"Accept": "text/html"})
            assert_eq(checks, "served_index_html_200", idx_st, 200)
            queue = re.findall(r'(?:src|href)="([^"]+\.(?:js|mjs|css)[^"]*)"', html)
            visited: set[str] = set()
            sourcemap_hits: list[str] = []
            map_404_failures: list[str] = []
            workspace_not_loaded_hits: list[str] = []
            dispatch_wired_modules: list[str] = []
            while queue:
                asset = queue.pop(0).split("?")[0]
                if not asset.startswith("/"):
                    asset = "/" + asset
                if asset in visited or asset.startswith("//") or asset.startswith("/http"):
                    continue
                visited.add(asset)
                st_a, text = http_request(f"http://127.0.0.1:{live_port}{asset}", headers={"Accept": "*/*"})
                if st_a == 200 and isinstance(text, str):
                    if "sourceMappingURL" in text:
                        sourcemap_hits.append(asset)
                    if "Workspace Not Loaded" in text:
                        workspace_not_loaded_hits.append(asset)
                    if "/api/amnion/v1/dispatch" in text or "dispatchAmnionIntent" in text:
                        dispatch_wired_modules.append(asset)
                    base_dir = asset.rsplit("/", 1)[0]
                    for imp in re.findall(r'''(?:import|from)\s+['"](\.[^'"]+\.(?:js|mjs))['"]''', text):
                        resolved = os.path.normpath(os.path.join(base_dir, imp))
                        if resolved not in visited:
                            queue.append(resolved)
                st_map, _ = http_request(f"http://127.0.0.1:{live_port}{asset}.map", headers={"Accept": "*/*"})
                if st_map != 404:
                    map_404_failures.append(f"{asset}.map:{st_map}")

            assert_eq(checks, "served_assets_zero_sourcemap_markers", sourcemap_hits, [])
            assert_eq(checks, "served_assets_all_map_probes_404", map_404_failures, [])
            assert_eq(checks, "served_assets_zero_workspace_not_loaded_gate", workspace_not_loaded_hits, [])
            assert_true(checks, "served_assets_wire_amnion_dispatch", len(dispatch_wired_modules) > 0, sorted(dispatch_wired_modules))
            observed_dispatch_notes["served_asset_count"] = len(visited)
            observed_dispatch_notes["dispatch_wired_modules"] = sorted(dispatch_wired_modules)
        finally:
            assert_eq(checks, "live_sigterm_clean_exit", stop_server(live_proc), 0)

        return {
            "schema_version": "darkmatter.qualification.contextual_interaction.v1",
            "version": version,
            "tag": manifest["tag"],
            "target": manifest["target"],
            "source_commit_full": manifest["source_commit_full"],
            "bundle_manifest_digest": manifest["bundle_manifest_digest"],
            "release_assets_sha256": {
                archive_path.name: archive_sha,
                "SHA256SUMS": checksums_sha,
                "release-manifest.json": manifest_sha,
            },
            "extracted_members_sha256": extracted_hashes,
            "codesign": signing,
            "bundled_components": bundled_summary,
            "synthetic_fixtures": {
                "alpha_payments_head_sha": alpha_sha,
                "beta_ledger_head_sha": beta_sha,
            },
            "observed_behavior": observed_dispatch_notes,
            "checks_passed": sum(1 for c in checks if c["passed"]),
            "checks_total": len(checks),
            "checks": checks,
            "not_qualified_by_this_script": [
                "Hosted Cloud observatory parity (decapodlabs.ai/darkmatter/ OAuth sign-in, hosted tenant snapshots, Cloud billing/entitlements)",
                "Interactive macOS microphone capture and native AppKit Darkmatter.app WebView GUI workflows",
                "Live third-party LLM provider execution (clean environment runs with provider.configured=false)",
                "Intel macOS (darwin/amd64) and Linux (linux/amd64, linux/arm64) binary artifacts",
            ],
        }


def main() -> int:
    parser = argparse.ArgumentParser(description="Qualify a packaged Darkmatter darwin/arm64 release against synthetic fixtures.")
    parser.add_argument("--version", default="5.2.10", help="Published Darkmatter version without leading 'v' (default: 5.2.10)")
    parser.add_argument("--assets-dir", type=Path, default=None, help="Optional local directory containing archive, SHA256SUMS, and release-manifest.json")
    parser.add_argument("--json-out", type=Path, default=None, help="Optional file path to write structured JSON qualification report")
    args = parser.parse_args()

    report = qualify(args.version, args.assets_dir)
    if args.json_out is not None:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    print(
        f"Darkmatter v{report['version']} ({report['target']}, {report['source_commit_full'][:12]}): "
        f"{report['checks_passed']}/{report['checks_total']} checks passed "
        f"[archive sha256={report['release_assets_sha256'][f'darkmatter_{args.version}_darwin_arm64.tar.gz'][:16]}...]"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
