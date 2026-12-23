"""TDD tests for HU-17 verifiable encrypted backup and restore drill scripts."""

import io
import os
import secrets
import shutil
import stat
import subprocess
import tarfile
import tempfile
import unittest
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parents[3]
BACKUP_DIR = REPO_ROOT / "infra" / "backup"
CONFIGMAP_PATH = REPO_ROOT / "k8s" / "backup" / "20-configmap-scripts.yaml"

PG_DUMP_SCRIPT = BACKUP_DIR / "pg-dump-all.sh"
FILESTORE_SCRIPT = BACKUP_DIR / "filestore-dump-all.sh"
PRUNE_SCRIPT = BACKUP_DIR / "prune-s3.sh"
RESTORE_DRILL_SCRIPT = BACKUP_DIR / "restore-drill.sh"


def _write_executable(path: Path, content: str) -> None:
    """Write an executable stub script to disk."""
    path.write_text(content, encoding="utf-8")
    path.chmod(path.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)


def _decrypt_file(src: Path, dst: Path, key: str) -> None:
    """Decrypt an AES-256-CBC PBKDF2 SHA-256 file using OpenSSL."""
    env = os.environ.copy()
    env["BACKUP_ENCRYPTION_KEY"] = key
    subprocess.run(
        [
            "openssl", "enc", "-d", "-aes-256-cbc",
            "-pbkdf2", "-iter", "600000", "-md", "sha256",
            "-pass", "env:BACKUP_ENCRYPTION_KEY",
            "-in", str(src), "-out", str(dst),
        ],
        check=True,
        env=env,
        capture_output=True,
    )


def _encrypt_file(src: Path, dst: Path, key: str) -> None:
    """Encrypt a file with AES-256-CBC PBKDF2 SHA-256 using OpenSSL."""
    env = os.environ.copy()
    env["BACKUP_ENCRYPTION_KEY"] = key
    subprocess.run(
        [
            "openssl", "enc", "-aes-256-cbc",
            "-pbkdf2", "-iter", "600000", "-md", "sha256",
            "-salt", "-pass", "env:BACKUP_ENCRYPTION_KEY",
            "-in", str(src), "-out", str(dst),
        ],
        check=True,
        env=env,
        capture_output=True,
    )


def _make_sample_tgz(target: Path, files: dict[str, bytes]) -> None:
    """Create a real gzip-compressed tar archive containing the given files."""
    with tarfile.open(target, "w:gz") as tar:
        for name, data in files.items():
            info = tarfile.TarInfo(name=name)
            info.size = len(data)
            tar.addfile(info, io.BytesIO(data))


class BackupScriptsTestBase(unittest.TestCase):
    """Base fixture with fake S3 store, logs, and stub CLI binaries."""

    def setUp(self) -> None:
        """Create temporary directories and default stub binaries."""
        self.tmp = tempfile.TemporaryDirectory(prefix="hu17-test-")
        self.root = Path(self.tmp.name)
        self.bin_dir = self.root / "bin"
        self.s3_dir = self.root / "s3"
        self.log_dir = self.root / "logs"
        self.state_dir = self.root / "state"
        self.work_tmp = self.root / "tmp"
        for d in (self.bin_dir, self.s3_dir, self.log_dir, self.state_dir, self.work_tmp):
            d.mkdir(parents=True, exist_ok=True)
        self.key = secrets.token_urlsafe(32)
        self.aws_log = self.log_dir / "aws.log"
        self.kubectl_log = self.log_dir / "kubectl.log"
        self.pg_log = self.log_dir / "pg.log"
        self._install_aws_stub()

    def tearDown(self) -> None:
        """Remove temporary workspace."""
        self.tmp.cleanup()

    def _base_env(self, **overrides: str) -> dict[str, str]:
        """Build isolated subprocess environment with stub bin ahead of PATH."""
        env = {
            "PATH": f"{self.bin_dir}:{os.environ['PATH']}",
            "HOME": str(self.work_tmp),
            "TMPDIR": str(self.work_tmp),
            "S3_ENDPOINT": "https://s3.example.test",
            "S3_BUCKET": "aei-backups",
            "AWS_ACCESS_KEY_ID": "test-access-key",
            "AWS_SECRET_ACCESS_KEY": "test-secret-key",
            "PGPASSWORD": "test-pg-password",
            "BACKUP_ENCRYPTION_KEY": self.key,
            "BACKUP_DATE": "2026-12-21",
            "STUB_S3_DIR": str(self.s3_dir),
            "STUB_LOG_DIR": str(self.log_dir),
            "STUB_STATE_DIR": str(self.state_dir),
        }
        for name, value in overrides.items():
            if value is None:
                env.pop(name, None)
            else:
                env[name] = value
        return env

    def _run_script(
        self, script: Path, env: dict[str, str]
    ) -> subprocess.CompletedProcess:
        """Execute a backup script with bash and capture stdout/stderr."""
        return subprocess.run(
            ["bash", str(script)],
            env=env,
            capture_output=True,
            text=True,
            timeout=60,
        )

    def _install_aws_stub(self) -> None:
        """Install a fake aws CLI supporting s3 cp/ls/rm and s3api head-object."""
        _write_executable(
            self.bin_dir / "aws",
            """#!/usr/bin/env bash
set -euo pipefail
LOG_FILE="${STUB_LOG_DIR}/aws.log"
S3_ROOT="${STUB_S3_DIR}"
printf '%s\\n' "$*" >> "$LOG_FILE"

if [ "${STUB_AWS_FAIL_ON:-}" != "" ] && echo "$*" | grep -q "$STUB_AWS_FAIL_ON"; then
  echo "stub aws forced failure for: $*" >&2
  exit 1
fi

args=("$@")
i=0
while [ $i -lt ${#args[@]} ]; do
  case "${args[$i]}" in
    --endpoint-url) i=$((i + 2)) ;;
    --no-verify-ssl) i=$((i + 1)) ;;
    *) break ;;
  esac
done

service="${args[$i]:-}"
cmd="${args[$((i + 1))]:-}"
rest=("${args[@]:$((i + 2))}")

if [ "$service" = "s3" ] && [ "$cmd" = "cp" ]; then
  src="${rest[0]}"
  dst="${rest[1]}"
  if [[ "$dst" == s3://* ]]; then
    rel="${dst#s3://}"
    bucket="${rel%%/*}"
    key="${rel#*/}"
    target="${S3_ROOT}/${bucket}/${key}"
    mkdir -p "$(dirname "$target")"
    if [ "$src" = "-" ]; then
      cat > "$target"
    else
      cp "$src" "$target"
    fi
  else
    rel="${src#s3://}"
    bucket="${rel%%/*}"
    key="${rel#*/}"
    source="${S3_ROOT}/${bucket}/${key}"
    if [ ! -f "$source" ]; then
      echo "NoSuchKey: $src" >&2
      exit 1
    fi
    if [ "$dst" = "-" ]; then
      cat "$source"
    else
      mkdir -p "$(dirname "$dst")"
      cp "$source" "$dst"
    fi
  fi
  exit 0
fi

if [ "$service" = "s3" ] && [ "$cmd" = "ls" ]; then
  uri="${rest[0]}"
  rel="${uri#s3://}"
  bucket="${rel%%/*}"
  prefix="${rel#*/}"
  base="${S3_ROOT}/${bucket}"
  if [ ! -d "${base}/${prefix}" ] && [ ! -f "${base}/${prefix}" ]; then
    exit 0
  fi
  find "${base}/${prefix}" -type f | sort | while IFS= read -r f; do
    key="${f#${base}/}"
    sz=$(wc -c < "$f" | tr -d '[:space:]')
    printf '2026-12-21 03:30:00 %10s %s\\n' "$sz" "$key"
  done
  exit 0
fi

if [ "$service" = "s3" ] && [ "$cmd" = "rm" ]; then
  uri="${rest[0]}"
  rel="${uri#s3://}"
  bucket="${rel%%/*}"
  key="${rel#*/}"
  target="${S3_ROOT}/${bucket}/${key}"
  rm -f "$target"
  exit 0
fi

if [ "$service" = "s3api" ] && [ "$cmd" = "head-object" ]; then
  bucket=""
  key=""
  query=""
  j=0
  while [ $j -lt ${#rest[@]} ]; do
    case "${rest[$j]}" in
      --bucket) bucket="${rest[$((j + 1))]}"; j=$((j + 2)) ;;
      --key) key="${rest[$((j + 1))]}"; j=$((j + 2)) ;;
      --query) query="${rest[$((j + 1))]}"; j=$((j + 2)) ;;
      --output) j=$((j + 2)) ;;
      *) j=$((j + 1)) ;;
    esac
  done
  target="${S3_ROOT}/${bucket}/${key}"
  if [ ! -f "$target" ]; then
    echo "NotFound: $key" >&2
    exit 1
  fi
  if [ "$query" = "ContentLength" ]; then
    if [ -n "${STUB_HEAD_SIZE_OVERRIDE:-}" ]; then
      echo "$STUB_HEAD_SIZE_OVERRIDE"
    else
      wc -c < "$target" | tr -d '[:space:]'
    fi
  elif [ "$query" = "LastModified" ]; then
    echo "${STUB_LAST_MODIFIED:-2026-12-21T03:30:00+00:00}"
  fi
  exit 0
fi

echo "Unsupported stub aws command: $*" >&2
exit 2
""",
        )

    def _install_pg_stubs(self) -> None:
        """Install fake psql, pg_dumpall, pg_dump, and pg_restore binaries."""
        _write_executable(
            self.bin_dir / "psql",
            """#!/usr/bin/env bash
set -euo pipefail
echo "psql $*" >> "${STUB_LOG_DIR}/pg.log"
sql=""
args=("$@")
i=0
while [ $i -lt ${#args[@]} ]; do
  if [ "${args[$i]}" = "-c" ] || [ "${args[$i]}" = "-tAc" ]; then
    sql="${args[$((i + 1))]}"
    i=$((i + 2))
  else
    i=$((i + 1))
  fi
done
if echo "$sql" | grep -q "pg_database"; then
  if [ -n "${STUB_DBS_SET:-}" ]; then
    printf '%b' "${STUB_DBS}"
  else
    printf 'admin\\nodoo_acme\\n'
  fi
  exit 0
fi
if echo "$sql" | grep -q "information_schema.tables"; then
  echo "${STUB_TABLE_COUNT:-42}"
  exit 0
fi
if echo "$sql" | grep -q "res_users"; then
  echo "${STUB_USER_COUNT:-5}"
  exit 0
fi
exit 0
""",
        )
        _write_executable(
            self.bin_dir / "pg_dumpall",
            """#!/usr/bin/env bash
set -euo pipefail
echo "pg_dumpall $*" >> "${STUB_LOG_DIR}/pg.log"
if [ "${STUB_PG_DUMPALL_FAIL:-0}" = "1" ]; then
  echo "pg_dumpall forced failure" >&2
  exit 1
fi
if [ "${STUB_PG_DUMPALL_EMPTY:-0}" = "1" ]; then
  exit 0
fi
printf '%s\\n' "-- PostgreSQL globals dump"
printf '%s\\n' "CREATE ROLE \\"odoo-acme\\" LOGIN;"
""",
        )
        _write_executable(
            self.bin_dir / "pg_dump",
            """#!/usr/bin/env bash
set -euo pipefail
echo "pg_dump $*" >> "${STUB_LOG_DIR}/pg.log"
db=""
out=""
args=("$@")
i=0
while [ $i -lt ${#args[@]} ]; do
  case "${args[$i]}" in
    -d) db="${args[$((i + 1))]}"; i=$((i + 2)) ;;
    -f) out="${args[$((i + 1))]}"; i=$((i + 2)) ;;
    *) i=$((i + 1)) ;;
  esac
done
if [ "${STUB_PG_DUMP_FAIL:-0}" = "1" ]; then
  echo "pg_dump forced failure for ${db}" >&2
  exit 1
fi
payload=""
if [ "${STUB_PG_DUMP_EMPTY:-0}" != "1" ]; then
  payload="PGDMP-PAYLOAD-${db}"
fi
if [ -n "$out" ]; then
  printf '%s' "$payload" > "$out"
else
  printf '%s' "$payload"
fi
""",
        )
        _write_executable(
            self.bin_dir / "pg_restore",
            """#!/usr/bin/env bash
set -euo pipefail
echo "pg_restore $*" >> "${STUB_LOG_DIR}/pg.log"
if [ "${1:-}" = "--list" ]; then
  if [ "${STUB_PG_RESTORE_LIST_FAIL:-0}" = "1" ]; then
    echo "pg_restore: error: input file is corrupt" >&2
    exit 1
  fi
  test -s "$2"
  echo "; TOC valid for $2"
  exit 0
fi
if [ "${STUB_PG_RESTORE_FAIL:-0}" = "1" ]; then
  echo "pg_restore forced restore failure" >&2
  exit 1
fi
exit 0
""",
        )

    def _install_kubectl_stub(self) -> None:
        """Install a fake kubectl supporting admin, running, and suspended tenants."""
        _write_executable(
            self.bin_dir / "kubectl",
            """#!/usr/bin/env bash
set -euo pipefail
echo "$*" >> "${STUB_LOG_DIR}/kubectl.log"
ns=""
args=("$@")
if [ "${args[0]:-}" = "-n" ]; then
  ns="${args[1]}"
  args=("${args[@]:2}")
fi
cmd="${args[0]:-}"
res="${args[1]:-}"

if [ -z "$ns" ] && [ "$cmd" = "get" ] && [ "$res" = "ns" ]; then
  echo "${STUB_TENANT_NAMESPACES:-odoo-acme}"
  exit 0
fi

if [ "$cmd" = "get" ] && [ "$res" = "pod" ]; then
  case "$ns" in
    odoo-admin)
      echo "${STUB_ADMIN_POD:-odoo-admin-abc}"
      ;;
    *)
      if [ "${STUB_TENANT_RUNNING:-1}" = "1" ]; then
        echo "${ns}-pod-1"
      else
        echo ""
      fi
      ;;
  esac
  exit 0
fi

if [ "$cmd" = "get" ] && [ "$res" = "pvc" ]; then
  pvc_name="${args[2]:-}"
  if [ "${STUB_TENANT_HAS_PVC:-1}" = "1" ] && [ "$pvc_name" = "odoo-data" ]; then
    echo "persistentvolumeclaim/odoo-data"
    exit 0
  fi
  if [ "$ns" = "odoo-admin" ] && [ "$pvc_name" = "odoo-admin-data" ]; then
    echo "persistentvolumeclaim/odoo-admin-data"
    exit 0
  fi
  exit 1
fi

if [ "$cmd" = "create" ]; then
  cat > "${STUB_STATE_DIR}/helper-${ns}.yaml"
  touch "${STUB_STATE_DIR}/helper-created-${ns}"
  exit 0
fi

if [ "$cmd" = "wait" ]; then
  exit 0
fi

if [ "$cmd" = "delete" ] && [ "$res" = "pod" ]; then
  pod_name="${args[2]:-}"
  touch "${STUB_STATE_DIR}/helper-deleted-${ns}-${pod_name}"
  exit 0
fi

if [ "$cmd" = "exec" ]; then
  idx=0
  for k in "${!args[@]}"; do
    if [ "${args[$k]}" = "--" ]; then
      idx=$((k + 1))
      break
    fi
  done
  exec_cmd=("${args[@]:$idx}")
  if [ "${exec_cmd[0]}" = "test" ] && [ "${exec_cmd[1]}" = "-d" ]; then
    checked_path="${exec_cmd[2]}"
    if [ "$checked_path" != "/var/lib/odoo/filestore" ]; then
      echo "Wrong filestore path queried: $checked_path" >&2
      exit 1
    fi
    if [ "${STUB_MISSING_FILESTORE_NS:-}" = "$ns" ]; then
      exit 1
    fi
    exit 0
  fi
  if [ "${exec_cmd[0]}" = "tar" ]; then
    if [ "${STUB_TAR_FAIL:-0}" = "1" ]; then
      echo "tar forced failure" >&2
      exit 2
    fi
    if [ "${STUB_TAR_CORRUPT:-0}" = "1" ]; then
      printf 'not-a-valid-gzip-stream'
      exit 0
    fi
    if [ "${STUB_TAR_EMPTY:-0}" = "1" ]; then
      exit 0
    fi
    cat "${STUB_STATE_DIR}/sample-${ns}.tgz"
    exit 0
  fi
fi

echo "Unsupported stub kubectl command: -n '$ns' ${args[*]}" >&2
exit 2
""",
        )


class TestSecurityFailClosed(BackupScriptsTestBase):
    """Ensure all backup scripts fail closed on missing keys or insecure HTTP."""

    def setUp(self) -> None:
        """Install stubs for fail-closed tests."""
        super().setUp()
        self._install_pg_stubs()
        self._install_kubectl_stub()

    def test_pg_dump_rejects_missing_encryption_key_before_s3(self) -> None:
        """pg-dump-all.sh fails when BACKUP_ENCRYPTION_KEY is absent."""
        res = self._run_script(PG_DUMP_SCRIPT, self._base_env(BACKUP_ENCRYPTION_KEY=None))
        self.assertNotEqual(res.returncode, 0)
        self.assertFalse(self.aws_log.exists())

    def test_pg_dump_rejects_short_encryption_key_before_s3(self) -> None:
        """pg-dump-all.sh fails when BACKUP_ENCRYPTION_KEY is under 24 chars."""
        res = self._run_script(PG_DUMP_SCRIPT, self._base_env(BACKUP_ENCRYPTION_KEY="short-key"))
        self.assertNotEqual(res.returncode, 0)
        self.assertFalse(self.aws_log.exists())

    def test_filestore_rejects_missing_or_short_key(self) -> None:
        """filestore-dump-all.sh rejects absent or weak encryption keys."""
        for bad_key in (None, "too-short"):
            res = self._run_script(FILESTORE_SCRIPT, self._base_env(BACKUP_ENCRYPTION_KEY=bad_key))
            self.assertNotIn(res.returncode, (0, 127))
            self.assertFalse(self.aws_log.exists())

    def test_scripts_reject_http_without_explicit_override(self) -> None:
        """All scripts refuse http:// S3_ENDPOINT unless S3_ALLOW_INSECURE_HTTP=1."""
        for script in (PG_DUMP_SCRIPT, FILESTORE_SCRIPT, PRUNE_SCRIPT):
            res = self._run_script(
                script,
                self._base_env(S3_ENDPOINT="http://minio.local:9000"),
            )
            self.assertNotIn(res.returncode, (0, 127), msg=f"{script.name} allowed http://")
            self.assertFalse(self.aws_log.exists())

    def test_aws_never_receives_no_verify_ssl_by_default(self) -> None:
        """Default S3_VERIFY_TLS=true never emits --no-verify-ssl."""
        _make_sample_tgz(
            self.state_dir / "sample-odoo-admin.tgz", {"admin/file.txt": b"admin-bytes"}
        )
        _make_sample_tgz(
            self.state_dir / "sample-odoo-acme.tgz", {"acme/file.txt": b"acme-bytes"}
        )
        for script in (PG_DUMP_SCRIPT, FILESTORE_SCRIPT, PRUNE_SCRIPT):
            res = self._run_script(script, self._base_env())
            self.assertEqual(res.returncode, 0, msg=f"{script.name} stderr: {res.stderr}")
        self.assertTrue(self.aws_log.exists())
        self.assertNotIn("--no-verify-ssl", self.aws_log.read_text(encoding="utf-8"))


class TestPgDumpAllScript(BackupScriptsTestBase):
    """Test pg-dump-all.sh globals, per-DB dumps, encryption, and failure paths."""

    def setUp(self) -> None:
        """Install postgres stubs."""
        super().setUp()
        self._install_pg_stubs()

    def test_happy_path_encrypts_globals_and_databases_roundtrip(self) -> None:
        """Globals and each DB are validated, encrypted, uploaded, and decryptable."""
        res = self._run_script(PG_DUMP_SCRIPT, self._base_env())
        self.assertEqual(res.returncode, 0, msg=res.stderr + res.stdout)

        globals_enc = self.s3_dir / "aei-backups/globals/2026-12-21.sql.enc"
        admin_enc = self.s3_dir / "aei-backups/pgdump/admin/2026-12-21.dump.enc"
        acme_enc = self.s3_dir / "aei-backups/pgdump/odoo_acme/2026-12-21.dump.enc"
        self.assertTrue(globals_enc.exists())
        self.assertTrue(admin_enc.exists())
        self.assertTrue(acme_enc.exists())

        # Ensure ciphertext is not plaintext.
        self.assertNotIn(b"CREATE ROLE", globals_enc.read_bytes())
        self.assertNotIn(b"PGDMP-PAYLOAD-admin", admin_enc.read_bytes())

        globals_dec = self.root / "globals.sql"
        admin_dec = self.root / "admin.dump"
        acme_dec = self.root / "acme.dump"
        _decrypt_file(globals_enc, globals_dec, self.key)
        _decrypt_file(admin_enc, admin_dec, self.key)
        _decrypt_file(acme_enc, acme_dec, self.key)

        self.assertIn("CREATE ROLE \"odoo-acme\" LOGIN;", globals_dec.read_text(encoding="utf-8"))
        self.assertEqual(admin_dec.read_text(encoding="utf-8"), "PGDMP-PAYLOAD-admin")
        self.assertEqual(acme_dec.read_text(encoding="utf-8"), "PGDMP-PAYLOAD-odoo_acme")

        pg_log = self.pg_log.read_text(encoding="utf-8")
        self.assertIn("--globals-only", pg_log)
        self.assertIn("ESCAPE '\\'", pg_log)
        self.assertIn("pg_restore --list", pg_log)
        self.assertNotIn(self.key, res.stdout + res.stderr + pg_log)

        aws_log = self.aws_log.read_text(encoding="utf-8")
        self.assertIn("head-object", aws_log)
        self.assertNotIn("--no-verify-ssl", aws_log)

    def test_fails_when_no_databases_found(self) -> None:
        """Empty database enumeration exits non-zero without uploading DB dumps."""
        res = self._run_script(
            PG_DUMP_SCRIPT, self._base_env(STUB_DBS_SET="1", STUB_DBS="")
        )
        self.assertNotEqual(res.returncode, 0)
        self.assertFalse((self.s3_dir / "aei-backups/pgdump").exists())

    def test_fails_and_skips_upload_when_pg_dump_fails_empty_or_corrupt(self) -> None:
        """Broken, empty, or invalid pg_restore --list dumps fail without uploading."""
        cases = [
            {"STUB_PG_DUMP_FAIL": "1"},
            {"STUB_PG_DUMP_EMPTY": "1"},
            {"STUB_PG_RESTORE_LIST_FAIL": "1"},
        ]
        for extra in cases:
            if (self.s3_dir / "aei-backups/pgdump").exists():
                shutil.rmtree(self.s3_dir / "aei-backups/pgdump")
            res = self._run_script(PG_DUMP_SCRIPT, self._base_env(**extra))
            self.assertNotEqual(res.returncode, 0, msg=f"case={extra}")
            self.assertFalse((self.s3_dir / "aei-backups/pgdump").exists(), msg=f"case={extra}")

    def test_fails_when_pg_dumpall_fails_or_head_object_mismatches(self) -> None:
        """pg_dumpall failures and remote size mismatches return non-zero."""
        res_globals = self._run_script(PG_DUMP_SCRIPT, self._base_env(STUB_PG_DUMPALL_FAIL="1"))
        self.assertNotEqual(res_globals.returncode, 0)
        self.assertFalse((self.s3_dir / "aei-backups/globals").exists())

        res_size = self._run_script(
            PG_DUMP_SCRIPT, self._base_env(STUB_HEAD_SIZE_OVERRIDE="1")
        )
        self.assertNotEqual(res_size.returncode, 0)


class TestFilestoreDumpAllScript(BackupScriptsTestBase):
    """Test filestore-dump-all.sh real path, errors, and suspended tenant helper pod."""

    def setUp(self) -> None:
        """Install kubectl stub and create sample tarballs."""
        super().setUp()
        self._install_kubectl_stub()
        _make_sample_tgz(
            self.state_dir / "sample-odoo-admin.tgz", {"admin/doc.pdf": b"admin-pdf"}
        )
        _make_sample_tgz(
            self.state_dir / "sample-odoo-acme.tgz", {"odoo_acme/img.png": b"acme-img"}
        )

    def test_uses_real_filestore_path_and_uploads_encrypted_archives(self) -> None:
        """Uses /var/lib/odoo/filestore and uploads decryptable .tgz.enc archives."""
        res = self._run_script(FILESTORE_SCRIPT, self._base_env())
        self.assertEqual(res.returncode, 0, msg=res.stderr + res.stdout)

        klog = self.kubectl_log.read_text(encoding="utf-8")
        self.assertIn("/var/lib/odoo/filestore", klog)
        self.assertNotIn(".local/share/Odoo/filestore", klog)

        acme_enc = self.s3_dir / "aei-backups/filestore/odoo_acme/2026-12-21.tgz.enc"
        self.assertTrue(acme_enc.exists())
        acme_dec = self.root / "acme.tgz"
        _decrypt_file(acme_enc, acme_dec, self.key)
        with tarfile.open(acme_dec, "r:gz") as tar:
            content = tar.extractfile("odoo_acme/img.png").read()
        self.assertEqual(content, b"acme-img")

    def test_fails_visibly_when_filestore_directory_missing(self) -> None:
        """Missing /var/lib/odoo/filestore fails non-zero instead of silent exit 0."""
        for ns in ("odoo-admin", "odoo-acme"):
            res = self._run_script(
                FILESTORE_SCRIPT, self._base_env(STUB_MISSING_FILESTORE_NS=ns)
            )
            self.assertNotEqual(res.returncode, 0, msg=f"missing path ignored for {ns}")

    def test_fails_and_skips_upload_on_tar_failure_or_corrupt_output(self) -> None:
        """tar failure, empty output, or invalid gzip aborts without uploading."""
        for extra in (
            {"STUB_TAR_FAIL": "1"},
            {"STUB_TAR_EMPTY": "1"},
            {"STUB_TAR_CORRUPT": "1"},
        ):
            if (self.s3_dir / "aei-backups/filestore").exists():
                shutil.rmtree(self.s3_dir / "aei-backups/filestore")
            res = self._run_script(FILESTORE_SCRIPT, self._base_env(**extra))
            self.assertNotEqual(res.returncode, 0, msg=f"case={extra}")
            self.assertFalse((self.s3_dir / "aei-backups/filestore").exists(), msg=f"case={extra}")

    def test_suspended_tenant_uses_hardened_readonly_helper_and_cleans_up(self) -> None:
        """Suspended tenant spawns non-root readOnly helper pod and deletes it even on error."""
        res = self._run_script(
            FILESTORE_SCRIPT,
            self._base_env(STUB_TENANT_RUNNING="0", STUB_TENANT_HAS_PVC="1"),
        )
        self.assertEqual(res.returncode, 0, msg=res.stderr + res.stdout)

        helper_yaml = self.state_dir / "helper-odoo-acme.yaml"
        self.assertTrue(helper_yaml.exists())
        manifest = yaml.safe_load(helper_yaml.read_text(encoding="utf-8"))
        spec = manifest["spec"]
        container = spec["containers"][0]
        self.assertFalse(spec["automountServiceAccountToken"])
        self.assertTrue(spec["securityContext"]["runAsNonRoot"])
        self.assertEqual(spec["securityContext"]["runAsUser"], 101)
        self.assertEqual(container["image"], "busybox:1.36")
        self.assertFalse(container["securityContext"]["allowPrivilegeEscalation"])
        self.assertEqual(container["securityContext"]["capabilities"]["drop"], ["ALL"])
        self.assertTrue(container["volumeMounts"][0]["readOnly"])
        self.assertTrue(spec["volumes"][0]["persistentVolumeClaim"]["readOnly"])
        self.assertTrue((self.state_dir / "helper-deleted-odoo-acme-backup-fs-reader").exists())

        # Now force S3 upload failure and ensure helper pod is still deleted.
        (self.state_dir / "helper-deleted-odoo-acme-backup-fs-reader").unlink()
        res_fail = self._run_script(
            FILESTORE_SCRIPT,
            self._base_env(
                STUB_TENANT_RUNNING="0",
                STUB_TENANT_HAS_PVC="1",
                STUB_AWS_FAIL_ON="filestore/odoo_acme/",
            ),
        )
        self.assertNotEqual(res_fail.returncode, 0)
        self.assertTrue((self.state_dir / "helper-deleted-odoo-acme-backup-fs-reader").exists())

    def test_hyphenated_tenant_slug_succeeds_in_pg_filestore_and_restore(self) -> None:
        """Real tenant slugs with hyphens (odoo_constructora-andina) are backed up and restored."""
        self._install_pg_stubs()
        tenant_ns = "odoo-constructora-andina"
        tenant_db = "odoo_constructora-andina"
        _make_sample_tgz(
            self.state_dir / f"sample-{tenant_ns}.tgz",
            {f"{tenant_db}/doc.pdf": b"pdf-content"},
        )
        pg_res = self._run_script(
            PG_DUMP_SCRIPT,
            self._base_env(STUB_DBS_SET="1", STUB_DBS=f"admin\\n{tenant_db}\\n"),
        )
        self.assertEqual(pg_res.returncode, 0, msg=pg_res.stderr + pg_res.stdout)
        fs_res = self._run_script(
            FILESTORE_SCRIPT,
            self._base_env(STUB_TENANT_NAMESPACES=tenant_ns, STUB_TENANT_RUNNING="1"),
        )
        self.assertEqual(fs_res.returncode, 0, msg=fs_res.stderr + fs_res.stdout)
        drill_res = self._run_script(
            RESTORE_DRILL_SCRIPT, self._base_env(TARGET_DB=tenant_db)
        )
        self.assertEqual(drill_res.returncode, 0, msg=drill_res.stderr + drill_res.stdout)
        self.assertIn("RESTORE_FILES=1", drill_res.stdout)


class TestPruneS3Script(BackupScriptsTestBase):
    """Test prune-s3.sh retention across pgdump, globals, and filestore."""

    def _seed_object(self, key: str) -> Path:
        """Create a dummy backup file in the fake S3 bucket."""
        path = self.s3_dir / "aei-backups" / key
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"encrypted-bytes")
        return path

    def test_enforces_retention_policy_across_all_prefixes(self) -> None:
        """Keeps 7d/4w/3m for pgdump & globals and 7d/4w for filestore (.enc + legacy)."""
        # Reference date: 2026-12-21 (Monday)
        keep_keys = [
            "pgdump/admin/2026-12-18.dump.enc",     # 3d ago
            "pgdump/admin/2026-11-29.dump.enc",     # Sunday, 22d ago (3w)
            "pgdump/admin/2026-10-01.dump.enc",     # 1st of month, 81d ago (2m)
            "globals/2026-12-19.sql.enc",           # 2d ago
            "globals/2026-12-06.sql.enc",           # Sunday, 15d ago (2w)
            "globals/2026-11-01.sql.enc",           # 1st of month, 50d ago (1m)
            "filestore/admin/2026-12-15.tgz.enc",   # 6d ago
            "filestore/admin/2026-12-13.tgz.enc",   # Sunday, 8d ago (1w)
            "pgdump/admin/2026-12-20.dump",         # legacy within 7d
        ]
        drop_keys = [
            "pgdump/admin/2026-12-10.dump.enc",     # Thursday, 11d ago
            "pgdump/admin/2026-08-01.dump.enc",     # 1st of month, 142d ago (4m > 3m)
            "globals/2026-12-09.sql.enc",           # Wednesday, 12d ago
            "filestore/admin/2026-12-01.tgz.enc",   # Tuesday 1st, 20d ago (no monthly keep)
            "filestore/admin/2026-11-08.tgz.enc",   # Sunday, 43d ago (6w > 4w)
            "filestore/admin/2026-12-08.tgz",       # legacy, Tuesday 13d ago
        ]
        for k in keep_keys + drop_keys:
            self._seed_object(k)

        res = self._run_script(PRUNE_SCRIPT, self._base_env())
        self.assertEqual(res.returncode, 0, msg=res.stderr + res.stdout)
        for k in keep_keys:
            self.assertTrue((self.s3_dir / "aei-backups" / k).exists(), msg=f"should keep {k}")
        for k in drop_keys:
            self.assertFalse((self.s3_dir / "aei-backups" / k).exists(), msg=f"should delete {k}")
        self.assertNotIn("--no-verify-ssl", self.aws_log.read_text(encoding="utf-8"))

    def test_fails_when_aws_s3_rm_fails(self) -> None:
        """Delete failures exit non-zero (no silent || true)."""
        self._seed_object("pgdump/admin/2026-12-10.dump.enc")
        res = self._run_script(PRUNE_SCRIPT, self._base_env(STUB_AWS_FAIL_ON="s3 rm"))
        self.assertNotEqual(res.returncode, 0)


class TestRestoreDrillScript(BackupScriptsTestBase):
    """Test restore-drill.sh end-to-end decrypt, restore, cleanup, and RTO/RPO metrics."""

    def setUp(self) -> None:
        """Install pg stubs and seed encrypted backup artifacts in fake S3."""
        super().setUp()
        self._install_pg_stubs()

        globals_plain = self.root / "src-globals.sql"
        globals_plain.write_text('CREATE ROLE "odoo-acme" LOGIN;\n', encoding="utf-8")
        dump_plain = self.root / "src-acme.dump"
        dump_plain.write_text("PGDMP-PAYLOAD-odoo_acme", encoding="utf-8")
        tgz_plain = self.root / "src-acme.tgz"
        _make_sample_tgz(tgz_plain, {"odoo_acme/att1.txt": b"hello-attachment"})

        for key, src in (
            ("globals/2026-12-21.sql.enc", globals_plain),
            ("pgdump/odoo_acme/2026-12-21.dump.enc", dump_plain),
            ("filestore/odoo_acme/2026-12-21.tgz.enc", tgz_plain),
        ):
            dst = self.s3_dir / "aei-backups" / key
            dst.parent.mkdir(parents=True, exist_ok=True)
            _encrypt_file(src, dst, self.key)

    def test_downloads_decrypts_restores_and_reports_rto_rpo(self) -> None:
        """Validates full restore drill, cleans up temp files, and emits RTO/RPO metrics."""
        res = self._run_script(
            RESTORE_DRILL_SCRIPT,
            self._base_env(
                TARGET_DB="odoo_acme",
                BACKUP_DATE="2026-12-21",
                STUB_LAST_MODIFIED="2026-12-21T03:30:00+00:00",
            ),
        )
        self.assertEqual(res.returncode, 0, msg=res.stderr + res.stdout)
        self.assertIn("RTO_SECONDS=", res.stdout)
        self.assertIn("RPO_HOURS=", res.stdout)
        self.assertIn("RESTORE_TABLES=42", res.stdout)
        self.assertIn("RESTORE_USERS=5", res.stdout)
        self.assertIn("RESTORE_FILES=1", res.stdout)
        self.assertNotIn(self.key, res.stdout + res.stderr)
        # Ensure working directory was cleaned up.
        leftovers = list(self.work_tmp.glob("aei-restore-drill.*"))
        self.assertEqual(leftovers, [])


class TestConfigMapParity(unittest.TestCase):
    """Ensure k8s/backup/20-configmap-scripts.yaml matches infra/backup/*.sh verbatim."""

    def test_configmap_scripts_match_source_byte_for_byte(self) -> None:
        """Each embedded script in 20-configmap-scripts.yaml matches its infra/backup file."""
        cm = yaml.safe_load(CONFIGMAP_PATH.read_text(encoding="utf-8"))
        data = cm["data"]
        for name in ("pg-dump-all.sh", "filestore-dump-all.sh", "prune-s3.sh"):
            source = (BACKUP_DIR / name).read_text(encoding="utf-8")
            self.assertIn(name, data)
            self.assertEqual(
                data[name],
                source,
                msg=f"ConfigMap entry {name} drifted from infra/backup/{name}",
            )


if __name__ == "__main__":
    unittest.main()
