# WAITCADE build and publication

## Local verification

Run from the repository root with Python 3.9+, uv 0.10.x and unzip. Twine checks the package metadata and rendered description. The build itself is offline. The first Twine run may download its tools.

```sh
python3 -m unittest discover -s waitcade -v
python3 release/build.py
python3 release/verify.py
uvx --from twine==7.0.0 twine check --strict dist/*.whl dist/*.tar.gz
(cd dist && shasum -a 256 -c SHA256SUMS)
```

Update `release/VERSION` and the installation examples for each release. The build stages the allowlisted modules from `release/build.py`, resolves the shared game modules and excludes previews, credentials, local hooks and saves. Update the manifest when adding games. The source distribution contains the installable Python package. The wheel is built from that source distribution. Only the wheel and source tarball go to PyPI. Keep the portable ZIP and checksums for direct downloads. Use only the three files named in the current `SHA256SUMS`.

Verification compares the three runtimes, installs the wheel offline, extracts the ZIP, launches all three agent fixtures and exercises game saves and resume. The build does not sign or notarize the macOS scripts.

## PyPI Trusted Publishing

The [workflow](../.github/workflows/publish.yml) verifies pull requests and pushes to main. Its default manual run is also a dry run. Download the tested artifacts from the Actions run. The publish job receives only verified distributions and a short-lived identity. No PyPI token belongs in the repository.

Before the first public upload, confirm the release rights and chosen license, ensure the linked documentation is accessible to the intended audience and check the package name again. Publishing will expose the packaged source even if the repository is private.

1. Sign in to [PyPI publishing settings](https://pypi.org/account/publishing/) and add a pending GitHub publisher for a new project. For an existing project you control, use its Publishing settings.
2. Enter the following values exactly. The workflow field takes the file name alone.

| PyPI field | Value |
| --- | --- |
| Project | `waitcade` |
| Owner | `krnomad` |
| Repository | `waitcade` |
| Workflow name | `publish.yml` |
| Environment | `pypi` |

3. Confirm the [GitHub environment](https://github.com/krnomad/waitcade/settings/environments) permits only the main branch. Add reviewer protection if available. Run the workflow with publication disabled and inspect the artifacts.
4. Only when ready to publish, select [Verify and publish WAITCADE](https://github.com/krnomad/waitcade/actions/workflows/publish.yml) on main, check the publication box and enter the exact version from `release/VERSION`. A mismatched version skips the publish job. Verify the resulting release on PyPI in a fresh environment.

See [PyPI's first-project guide](https://docs.pypi.org/trusted-publishers/creating-a-project-through-oidc/) and [Trusted Publishing workflow reference](https://docs.pypi.org/trusted-publishers/using-a-publisher/).

## 한국어 요약

위 검증 명령을 저장소 최상위에서 실행한다. `main` 푸시와 PR은 빌드와 검증만 수행한다. GitHub Actions에서 빌드 결과를 내려받아 확인할 수 있다. 첫 공개 전에는 배포 권리, 라이선스, 이름과 문서 공개 범위를 확인한다. [PyPI 게시 설정](https://pypi.org/account/publishing/)에서 위 표대로 GitHub 게시자를 등록한다. 게시자 등록만으로 이름이 예약되지는 않는다. 실제 공개는 `main`에서 수동 실행할 때 게시 항목을 체크하고 현재 버전을 정확히 입력한 경우에만 진행된다. ZIP은 직접 배포용이며 PyPI에는 wheel과 소스 배포본만 올라간다.
