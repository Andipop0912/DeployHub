import os
import sys
import unittest
from unittest.mock import patch, MagicMock

# Add backend directory to sys.path
backend_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "backend"))
sys.path.insert(0, backend_path)

from services.repository_scanner import (
    RepositoryScanner,
    BuildProfile,
    RequirementsTxtDetector,
    PyProjectTomlDetector,
    PackageJsonDetector,
    PomXmlDetector,
    BuildGradleDetector,
    GoModDetector,
    CargoTomlDetector,
    ComposerJsonDetector,
    GemfileDetector,
    CsprojDetector,
    DockerfileDetector
)
from services.build_configuration_service import BuildConfigurationService


class TestRepositoryScanner(unittest.TestCase):
    def setUp(self):
        self.scanner = RepositoryScanner()

    # ==========================================
    # 1. INDIVIDUAL DETECTORS CONTENT INSPECTION
    # ==========================================
    
    def test_requirements_txt_fastapi(self):
        detector = RequirementsTxtDetector()
        content = "fastapi==0.100.0\nuvicorn>=0.22.0"
        profile = detector.detect(content, "backend", [])
        self.assertIsNotNone(profile)
        self.assertEqual(profile.framework, "fastapi")
        self.assertEqual(profile.language, "python")
        self.assertEqual(profile.runtime, "python")
        self.assertEqual(profile.exposed_port, 8000)
        self.assertEqual(profile.root_directory, "backend")

    def test_requirements_txt_django(self):
        detector = RequirementsTxtDetector()
        content = "Django>=4.2.0\ngunicorn"
        profile = detector.detect(content, "api", [])
        self.assertIsNotNone(profile)
        self.assertEqual(profile.framework, "django")
        self.assertEqual(profile.language, "python")
        self.assertEqual(profile.runtime, "python")
        self.assertEqual(profile.root_directory, "api")

    def test_requirements_txt_flask_fallback(self):
        detector = RequirementsTxtDetector()
        content = "flask==2.3.0\nrequests"
        profile = detector.detect(content, "", [])
        self.assertIsNotNone(profile)
        self.assertEqual(profile.framework, "flask")
        self.assertEqual(profile.exposed_port, 5000)

    def test_pyproject_toml_poetry_fastapi(self):
        detector = PyProjectTomlDetector()
        content = """
        [tool.poetry]
        name = "fastapi-poetry"
        
        [tool.poetry.dependencies]
        python = "^3.12"
        fastapi = "^0.95.0"
        """
        profile = detector.detect(content, "server", [])
        self.assertIsNotNone(profile)
        self.assertEqual(profile.framework, "fastapi")
        self.assertEqual(profile.package_manager, "poetry")
        self.assertIn("poetry run uvicorn", profile.run_command)

    def test_package_json_nextjs(self):
        detector = PackageJsonDetector()
        content = '{"dependencies": {"next": "^13.4.0", "react": "^18.2.0"}}'
        profile = detector.detect(content, "frontend", ["frontend/package.json", "frontend/package-lock.json"])
        self.assertIsNotNone(profile)
        self.assertEqual(profile.framework, "nextjs")
        self.assertEqual(profile.runtime, "node")
        self.assertEqual(profile.exposed_port, 3000)
        self.assertEqual(profile.root_directory, "frontend")

    def test_package_json_nestjs(self):
        detector = PackageJsonDetector()
        content = '{"dependencies": {"@nestjs/core": "^10.0.0"}}'
        profile = detector.detect(content, "app", [])
        self.assertIsNotNone(profile)
        self.assertEqual(profile.framework, "nestjs")
        self.assertEqual(profile.language, "typescript")

    def test_package_json_express(self):
        detector = PackageJsonDetector()
        content = '{"dependencies": {"express": "^4.18.2"}}'
        profile = detector.detect(content, "", [])
        self.assertIsNotNone(profile)
        self.assertEqual(profile.framework, "express")

    def test_package_json_vite(self):
        detector = PackageJsonDetector()
        content = '{"devDependencies": {"vite": "^4.3.0"}}'
        profile = detector.detect(content, "ui", [])
        self.assertIsNotNone(profile)
        self.assertEqual(profile.framework, "vite")
        self.assertEqual(profile.exposed_port, 4173)

    def test_pom_xml_springboot(self):
        detector = PomXmlDetector()
        content = """
        <project>
            <dependencies>
                <dependency>
                    <groupId>org.springframework.boot</groupId>
                    <artifactId>spring-boot-starter-web</artifactId>
                </dependency>
            </dependencies>
        </project>
        """
        profile = detector.detect(content, "", [])
        self.assertIsNotNone(profile)
        self.assertEqual(profile.framework, "springboot")
        self.assertEqual(profile.language, "java")
        self.assertEqual(profile.exposed_port, 8080)

    def test_build_gradle_springboot(self):
        detector = BuildGradleDetector()
        content = 'implementation "org.springframework.boot:spring-boot-starter-web"'
        profile = detector.detect(content, "", [])
        self.assertIsNotNone(profile)
        self.assertEqual(profile.framework, "springboot")

    def test_go_mod(self):
        detector = GoModDetector()
        profile = detector.detect("module github.com/user/app\ngo 1.21", "services/auth", [])
        self.assertIsNotNone(profile)
        self.assertEqual(profile.language, "go")
        self.assertEqual(profile.exposed_port, 8080)
        self.assertEqual(profile.root_directory, "services/auth")

    def test_cargo_toml(self):
        detector = CargoTomlDetector()
        profile = detector.detect("[package]\nrust-version = \"1.75\"", "rust-service", [])
        self.assertIsNotNone(profile)
        self.assertEqual(profile.language, "rust")
        self.assertEqual(profile.exposed_port, 8080)

    def test_composer_json_laravel(self):
        detector = ComposerJsonDetector()
        content = '{"require": {"laravel/framework": "^10.0"}}'
        profile = detector.detect(content, "", [])
        self.assertIsNotNone(profile)
        self.assertEqual(profile.framework, "laravel")
        self.assertEqual(profile.language, "php")

    def test_gemfile_rails(self):
        detector = GemfileDetector()
        content = "gem 'rails'\ngem 'sqlite3'"
        profile = detector.detect(content, "api", [])
        self.assertIsNotNone(profile)
        self.assertEqual(profile.framework, "rails")
        self.assertEqual(profile.language, "ruby")

    def test_csproj_dotnet(self):
        detector = CsprojDetector()
        profile = detector.detect("<Project Sdk=\"Microsoft.NET.Sdk.Web\">", "", [])
        self.assertIsNotNone(profile)
        self.assertEqual(profile.framework, "aspnetcore")
        self.assertEqual(profile.language, "csharp")

    def test_dockerfile(self):
        detector = DockerfileDetector()
        profile = detector.detect("FROM python:3.12", "docker", [])
        self.assertIsNotNone(profile)
        self.assertEqual(profile.framework, "docker")
        self.assertEqual(profile.language, "dockerfile")
        self.assertEqual(profile.dockerfile_path, "docker/Dockerfile")

    # ==========================================
    # 2. FRAMEWORK CONFLICTS & HEALTH
    # ==========================================
    
    def test_framework_conflict_detection(self):
        detector = RequirementsTxtDetector()
        content = "fastapi==0.100.0\nDjango>=4.2.0\nflask==2.3.0"
        profile = detector.detect(content, "api", [])
        self.assertIsNotNone(profile)
        self.assertEqual(len(profile.framework_candidates), 3)
        self.assertAlmostEqual(profile.confidence_score, 0.33, places=2)

        report = BuildConfigurationService.generate_health_report([profile])
        self.assertEqual(report["health_status"], "WARNING")
        self.assertTrue(any("Multiple conflicting frameworks" in w for w in report["warnings"]))

    # ==========================================
    # 3. MOCK INTEGRATIONS & MULTI-ROOT
    # ==========================================
    
    def test_mock_single_python(self):
        profiles = self.scanner.scan_repository(owner="mockowner", repo="single-python")
        self.assertEqual(len(profiles), 1)
        self.assertEqual(profiles[0].framework, "flask")
        self.assertEqual(profiles[0].language, "python")

    def test_mock_nested_backend_and_react(self):
        profiles = self.scanner.scan_repository(owner="mockowner", repo="nested-backend")
        self.assertEqual(len(profiles), 2)
        
        backend = next(p for p in profiles if p.root_directory == "backend")
        frontend = next(p for p in profiles if p.root_directory == "frontend")
        
        self.assertEqual(backend.framework, "fastapi")
        self.assertEqual(frontend.framework, "react")

    def test_mock_unknown_repository(self):
        profiles = self.scanner.scan_repository(owner="mockowner", repo="unknown-repo")
        self.assertEqual(len(profiles), 1)
        self.assertEqual(profiles[0].framework, "custom")
        self.assertEqual(profiles[0].language, "unknown")

        report = BuildConfigurationService.generate_health_report(profiles)
        self.assertEqual(report["health_status"], "UNHEALTHY")

    def test_mock_mixed_language(self):
        profiles = self.scanner.scan_repository(owner="mockowner", repo="mixed-lang-repo")
        self.assertEqual(len(profiles), 2)
        
        api = next(p for p in profiles if p.root_directory == "api")
        web = next(p for p in profiles if p.root_directory == "web")
        
        self.assertEqual(api.framework, "flask")
        self.assertEqual(web.framework, "express")


if __name__ == "__main__":
    unittest.main()
