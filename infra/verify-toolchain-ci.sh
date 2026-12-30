#!/usr/bin/env bash
# Generate reviewed-candidate lock with independently signed tool artifacts.
set -euo pipefail
umask 077
root="$(mktemp -d)"
trap 'test -z "${root:-}" || rm -rf -- "$root"' EXIT
key=C874011F0AB405110D02105534365D9472D7468F
mkdir -m 700 "$root/gpg" "$root/bin" "$root/module" "$root/home" "$root/mirror"
export GNUPGHOME="$root/gpg"
fetch() { curl --proto '=https' --proto-redir '=https' --tlsv1.2 --fail --silent --show-error --location --retry 2 --max-time 180 --output "$2" "$1"; }
fetch https://www.hashicorp.com/.well-known/pgp-key.txt "$root/key.asc"
gpg --batch --import "$root/key.asc"
gpg --batch --with-colons --list-keys "$key" | grep -F "fpr:::::::::$key:"
gpg --batch --export "$key" > "$root/trusted.gpg"
release() {
  local product="$1" version="$2" base name archive
  base="https://releases.hashicorp.com/$product/$version"
  name="${product}_${version}"
  archive="${name}_linux_amd64.zip"
  fetch "$base/$archive" "$root/$archive"
  fetch "$base/${name}_SHA256SUMS" "$root/${name}_SHA256SUMS"
  fetch "$base/${name}_SHA256SUMS.72D7468F.sig" "$root/${name}_SHA256SUMS.sig"
  gpgv --keyring "$root/trusted.gpg" "$root/${name}_SHA256SUMS.sig" "$root/${name}_SHA256SUMS"
  awk -v filename="$archive" '$2==filename {print; n++} END{if(n!=1)exit 1}' "$root/${name}_SHA256SUMS" > "$root/$archive.check"
  (cd "$root" && sha256sum --check "$archive.check")
}
release terraform 1.17.2
release terraform-provider-aws 6.75.0
unzip -j "$root/terraform_1.17.2_linux_amd64.zip" terraform -d "$root/bin"
chmod 700 "$root/bin/terraform"
provider="$root/terraform-provider-aws_6.75.0_linux_amd64.zip"
mkdir -p "$root/mirror/registry.terraform.io/hashicorp/aws"
cp "$provider" "$root/mirror/registry.terraform.io/hashicorp/aws/"
cp infra/workspace/*.tf "$root/module/"
mkdir "$root/module/tests"
cp infra/workspace/tests/offline.tftest.hcl "$root/module/tests/"
# Enforce kernel network namespace isolation with dropped uid/gid; no fallback.
offline() {
  sudo unshare --net --setuid "$(id -u)" --setgid "$(id -g)" --     env -i HOME="$root/home" PATH=/usr/bin:/bin TF_IN_AUTOMATION=1 TF_INPUT=0     CHECKPOINT_DISABLE=1 AWS_EC2_METADATA_DISABLED=true "$@"
}
offline "$root/bin/terraform" version
offline "$root/bin/terraform" -chdir="$root/module" providers lock -fs-mirror="$root/mirror" -platform=linux_amd64 registry.terraform.io/hashicorp/aws
offline "$root/bin/terraform" -chdir="$root/module" fmt -recursive
python - "$root" <<'PY'
import base64, hashlib, json, pathlib, sys
root=pathlib.Path(sys.argv[1])
def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()
lock=root/'module/.terraform.lock.hcl'
print('TF_CANDIDATE_MANIFEST '+json.dumps({'status':'verified','terraform_version':'1.17.2','provider_version':'6.75.0','verified_terraform_binary_sha256':digest(root/'bin/terraform'),'verified_provider_zip_sha256':digest(root/'terraform-provider-aws_6.75.0_linux_amd64.zip'),'verified_lockfile_sha256':digest(lock),'signing_key_fingerprint':'C874011F0AB405110D02105534365D9472D7468F','terraform_archive_sha256':digest(root/'terraform_1.17.2_linux_amd64.zip')}))
for p in [lock,*sorted((root/'module').glob('*.tf')),*sorted((root/'module/tests').glob('*.hcl'))]:
    data=p.read_bytes()
    print('TF_CANDIDATE_FILE '+str(p.relative_to(root/'module'))+' '+digest(p)+' '+base64.b64encode(data).decode())
print('TF_CANDIDATE_ONLY — reviewed signed archives and candidate lock; native validation/mock tests not yet executed')
PY

# Second phase: verify immutable reviewed values and run the fixed mock-only runner.
if python -c 'import json; assert json.load(open("infra/toolchain.json"))["status"] == "verified"'; then
  cmp "$root/module/.terraform.lock.hcl" infra/workspace/.terraform.lock.hcl
  for f in main.tf outputs.tf variables.tf versions.tf tests/offline.tftest.hcl; do
    cmp "$root/module/$f" "infra/workspace/$f"
  done
  offline /usr/bin/python3 -B - "$root/bin/terraform" "$provider" <<'PY'
import json, sys
from pathlib import Path
from app.terraform_verify import mock_verify
r=mock_verify(Path(sys.argv[1]),Path(sys.argv[2]))
print("NATIVE_MOCK_RESULTS "+json.dumps(r))
assert [x.get("command") for x in r]==["fmt","init","validate","test"]
assert all(x.get("exit_code")==0 for x in r)
assert r[-1].get("test_counts")=={"passed":3,"failed":0}
PY
else
  echo "Toolchain remains a candidate; refusal to accept unchecked output."
  exit 1
fi
