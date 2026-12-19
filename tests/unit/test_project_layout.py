from pathlib import Path

import pytest


REPOSITORY_ROOT = Path(__file__).resolve().parents[2]


@pytest.mark.unit
def test_approved_documents_are_present() -> None:
    required_docs = (
        "01_PRD.md",
        "02_System_Architecture.md",
        "03_Implementation_Specification.md",
        "04_Implementation_Readiness_Assessment.md",
        "05_Decision_Register.md",
        "06_Data_Specification.md",
        "07_Environment_Verification.md",
        "08_Readiness_Reassessment.md",
    )

    docs_dir = REPOSITORY_ROOT / "docs"
    assert all((docs_dir / name).is_file() for name in required_docs)
    assert (
        REPOSITORY_ROOT / ".github" / "copilot-instructions.md"
    ).is_file()


@pytest.mark.unit
def test_src_layout_package_is_importable() -> None:
    import resourceiq

    assert resourceiq.__name__ == "resourceiq"


@pytest.mark.unit
def test_required_t01_layout_directories_exist() -> None:
    required_directories = (
        "docs/evaluation",
        "config",
        "data/synthetic",
        "database",
        "scripts",
        "src/resourceiq",
        "tests/fixtures",
        "tests/unit",
        "tests/integration",
        "tests/end_to_end",
    )

    assert all(
        (REPOSITORY_ROOT / relative_path).is_dir()
        for relative_path in required_directories
    )


@pytest.mark.unit
def test_t01_has_no_application_implementation_files() -> None:
    forbidden_files = (
        "app.py",
        "src/resourceiq/settings.py",
        "src/resourceiq/contracts.py",
        ".env",
        ".env.example",
    )

    assert all(
        not (REPOSITORY_ROOT / relative_path).exists()
        for relative_path in forbidden_files
    )
