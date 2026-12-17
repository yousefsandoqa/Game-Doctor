"""Build an unsigned x64 MSIX package for Microsoft Store submission."""

import argparse
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

PACKAGE_NAME = "YousefSandoqa.GameDoctor"
PUBLISHER = "CN=269DBC14-5610-4B99-9EC7-F1D2B74934F6"
PRODUCT_NAME = "Game Doctor"
PUBLISHER_DISPLAY_NAME = "Yousef Sandoqa"


def store_package_version(app_version: str) -> str:
    """Map a three-part app version into Store's four-part version format.

    Store package versions require a nonzero first field and a zero fourth field.
    The second field encodes app major/minor so versions remain monotonic.
    """
    match = re.fullmatch(r"v?(\d+)\.(\d+)\.(\d+)", app_version)
    if not match:
        raise ValueError(f"Expected a three-part version, got {app_version!r}")
    major, minor, patch = (int(value) for value in match.groups())
    encoded_minor = major * 1000 + minor
    if encoded_minor > 65535 or patch > 65535:
        raise ValueError("Version exceeds the Microsoft Store package version limits")
    return f"1.{encoded_minor}.{patch}.0"


def project_version(repository_root: Path) -> str:
    pyproject = (repository_root / "pyproject.toml").read_text(encoding="utf-8")
    match = re.search(r'(?m)^version\s*=\s*"(\d+\.\d+\.\d+)"\s*$', pyproject)
    if not match:
        raise ValueError("Could not find a three-part project version in pyproject.toml")
    return match.group(1)


def resolve_store_version(ref_name: str | None, repository_root: Path) -> str:
    """Use a semantic version tag, or the project version for manual branch runs."""
    if ref_name and (ref_name.startswith("v") or re.fullmatch(r"\d+\.\d+\.\d+", ref_name)):
        return store_package_version(ref_name)
    return store_package_version(project_version(repository_root))


def render_manifest(version: str) -> str:
    return f'''<?xml version="1.0" encoding="utf-8"?>
<Package xmlns="http://schemas.microsoft.com/appx/manifest/foundation/windows10"
         xmlns:uap="http://schemas.microsoft.com/appx/manifest/uap/windows10"
         xmlns:rescap="http://schemas.microsoft.com/appx/manifest/foundation/windows10/restrictedcapabilities"
         IgnorableNamespaces="uap rescap">
  <Identity Name="{PACKAGE_NAME}" Publisher="{PUBLISHER}" Version="{version}" ProcessorArchitecture="x64" />
  <Properties>
    <DisplayName>{PRODUCT_NAME}</DisplayName>
    <PublisherDisplayName>{PUBLISHER_DISPLAY_NAME}</PublisherDisplayName>
    <Logo>Assets\\StoreLogo.png</Logo>
  </Properties>
  <Dependencies>
    <TargetDeviceFamily Name="Windows.Desktop" MinVersion="10.0.17763.0" MaxVersionTested="10.0.26100.0" />
  </Dependencies>
  <Resources>
    <Resource Language="en-us" />
  </Resources>
  <Applications>
    <Application Id="GameDoctor" Executable="GameDoctor.exe" EntryPoint="Windows.FullTrustApplication">
      <uap:VisualElements DisplayName="{PRODUCT_NAME}"
                          Description="A desktop companion for diagnosing game lag and PC health."
                          BackgroundColor="#0F172A"
                          Square150x150Logo="Assets\\Square150x150Logo.png"
                          Square44x44Logo="Assets\\Square44x44Logo.png" />
    </Application>
  </Applications>
  <Capabilities>
    <rescap:Capability Name="runFullTrust" />
  </Capabilities>
</Package>
'''


def create_logo_assets(assets_dir: Path) -> None:
    """Generate the required package logos using Pillow at build time."""
    from PIL import Image, ImageDraw

    base = Image.new("RGBA", (256, 256), (15, 23, 42, 255))
    draw = ImageDraw.Draw(base)
    draw.rounded_rectangle((12, 12, 244, 244), radius=52, fill=(30, 41, 59, 255))
    draw.line(
        [(40, 142), (82, 142), (105, 88), (143, 183), (172, 119), (216, 119)],
        fill=(59, 130, 246, 255),
        width=18,
        joint="curve",
    )
    draw.ellipse((198, 101, 234, 137), fill=(185, 244, 93, 255))
    for filename, size in (
        ("StoreLogo.png", 50),
        ("Square44x44Logo.png", 44),
        ("Square150x150Logo.png", 150),
    ):
        base.resize((size, size), Image.Resampling.LANCZOS).save(assets_dir / filename)


def build_package(source: Path, output: Path, makeappx: Path, version: str) -> None:
    if not source.is_dir() or not (source / "GameDoctor.exe").is_file():
        raise ValueError(f"PyInstaller application folder is missing GameDoctor.exe: {source}")
    if not makeappx.is_file():
        raise ValueError(f"MakeAppx.exe was not found: {makeappx}")

    output.parent.mkdir(parents=True, exist_ok=True)
    output.unlink(missing_ok=True)
    with tempfile.TemporaryDirectory(prefix="gamedoctor-msix-") as temp_dir:
        package_root = Path(temp_dir) / "package"
        shutil.copytree(source, package_root)
        assets_dir = package_root / "Assets"
        assets_dir.mkdir()
        create_logo_assets(assets_dir)
        (package_root / "AppxManifest.xml").write_text(
            render_manifest(version), encoding="utf-8"
        )
        subprocess.run(
            [str(makeappx), "pack", "/d", str(package_root), "/p", str(output), "/o"],
            check=True,
        )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--makeappx", type=Path, required=True)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--version", help="Three-part app version or v-prefixed release tag")
    args = parser.parse_args()

    repository_root = Path(__file__).resolve().parents[1]
    version = resolve_store_version(args.version, repository_root)
    build_package(args.source, args.output, args.makeappx, version)
    print(f"Created {args.output} with package version {version}")


if __name__ == "__main__":
    main()
