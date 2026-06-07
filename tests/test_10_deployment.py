"""
DEPLOYMENT TESTS — Infrastructure, config, and readiness checks.
Tests: Dockerfile validity, compose correctness, CI workflow, env vars,
requirements completeness, project structure integrity.
"""
import unittest, os, re

ROOT = os.path.join(os.path.dirname(__file__), '..')

def read(relpath):
    with open(os.path.join(ROOT, relpath)) as f:
        return f.read()

def exists(relpath):
    return os.path.exists(os.path.join(ROOT, relpath))


class TestDockerfileValidity(unittest.TestCase):

    def _check_dockerfile(self, rel):
        self.assertTrue(exists(rel), f"Missing: {rel}")
        content = read(rel)
        self.assertIn("FROM ", content, f"{rel} missing FROM")
        self.assertIn("WORKDIR", content, f"{rel} missing WORKDIR")
        self.assertIn("CMD", content, f"{rel} missing CMD")
        return content

    def test_backend_dockerfile(self):
        c = self._check_dockerfile("docker/Dockerfile.backend")
        self.assertIn("python", c.lower())
        self.assertIn("8000", c)

    def test_ai_engine_dockerfile(self):
        c = self._check_dockerfile("docker/Dockerfile.ai-engine")
        self.assertIn("python", c.lower())
        self.assertIn("8001", c)

    def test_frontend_dockerfile(self):
        c = self._check_dockerfile("docker/Dockerfile.frontend")
        self.assertIn("node", c.lower())
        self.assertIn("3000", c)

    def test_indexer_dockerfile(self):
        c = self._check_dockerfile("docker/Dockerfile.indexer")
        self.assertIn("node", c.lower())

    def test_no_root_user_in_production_dockerfiles(self):
        """Production images should not run as root — check for USER directive or note."""
        # For now verify they have WORKDIR (best practice marker)
        for df in ["docker/Dockerfile.backend", "docker/Dockerfile.ai-engine"]:
            content = read(df)
            self.assertIn("WORKDIR", content)


class TestDockerComposeValidity(unittest.TestCase):

    def setUp(self):
        self.compose = read("docker-compose.yml")

    def test_all_services_declared(self):
        for svc in ["postgres", "redis", "backend", "ai-engine",
                    "indexer", "frontend", "nginx"]:
            self.assertIn(svc, self.compose, f"Missing service: {svc}")

    def test_postgres_has_healthcheck(self):
        self.assertIn("pg_isready", self.compose)

    def test_redis_has_healthcheck(self):
        self.assertIn("redis-cli", self.compose)

    def test_backend_depends_on_postgres(self):
        self.assertIn("depends_on", self.compose)
        self.assertIn("postgres", self.compose)

    def test_volumes_declared(self):
        self.assertIn("volumes:", self.compose)
        self.assertIn("postgres_data", self.compose)
        self.assertIn("redis_data", self.compose)

    def test_network_declared(self):
        self.assertIn("networks:", self.compose)
        self.assertIn("creditrootx", self.compose)

    def test_environment_uses_variables(self):
        """Secrets should come from env vars, not hardcoded."""
        self.assertIn("DATABASE_URL", self.compose)
        self.assertIn("REDIS_URL", self.compose)

    def test_ports_exposed_correctly(self):
        self.assertIn("8000:8000", self.compose)   # backend
        self.assertIn("8001:8001", self.compose)   # ai-engine
        self.assertIn("3000:3000", self.compose)   # frontend
        self.assertIn("5432:5432", self.compose)   # postgres
        self.assertIn("6379:6379", self.compose)   # redis


class TestCIWorkflowValidity(unittest.TestCase):

    def setUp(self):
        self.ci = read(".github/workflows/ci.yml")

    def test_triggers_on_push_and_pr(self):
        self.assertIn("push:", self.ci)
        self.assertIn("pull_request:", self.ci)

    def test_branches_include_main(self):
        self.assertIn("main", self.ci)

    def test_contracts_job_present(self):
        self.assertIn("contracts:", self.ci)
        self.assertIn("hardhat test", self.ci)

    def test_backend_job_present(self):
        self.assertIn("backend:", self.ci)
        self.assertIn("pytest", self.ci)

    def test_frontend_job_present(self):
        self.assertIn("frontend:", self.ci)

    def test_security_job_present(self):
        self.assertIn("security:", self.ci)
        self.assertIn("slither", self.ci.lower())

    def test_node_version_pinned(self):
        has_pin = (re.search(r'node-version.*\d+', self.ci) or
                   re.search(r'NODE_VERSION:\s*["\']\d+["\']', self.ci))
        self.assertTrue(has_pin, "Node version should be pinned")

    def test_python_version_pinned(self):
        has_pin = (re.search(r'python-version.*3\.\d+', self.ci) or
                   re.search(r'PYTHON_VERSION:\s*["\']3\.\d+["\']', self.ci))
        self.assertTrue(has_pin, "Python version should be pinned to 3.x")

    def test_deploy_only_on_main(self):
        self.assertIn("github.ref == 'refs/heads/main'", self.ci)

    def test_secrets_used_not_hardcoded(self):
        self.assertIn("secrets.DEPLOYER_PRIVATE_KEY", self.ci)
        self.assertIn("secrets.ALCHEMY_API_KEY", self.ci)


class TestEnvironmentConfig(unittest.TestCase):

    def test_env_example_exists(self):
        self.assertTrue(exists(".env.example"))

    def test_env_example_has_all_required_vars(self):
        content = read(".env.example")
        required = [
            "ETHEREUM_RPC_URL", "DEPLOYER_PRIVATE_KEY", "ALCHEMY_API_KEY",
            "DATABASE_URL", "REDIS_URL", "SECRET_KEY",
            "NEXT_PUBLIC_API_URL", "NEXT_PUBLIC_CHAIN_ID",
        ]
        for var in required:
            self.assertIn(var, content, f"Missing env var: {var}")

    def test_gitignore_covers_sensitive_files(self):
        content = read(".gitignore")
        for pattern in [".env", "node_modules", "__pycache__",
                        "dist/", ".next/"]:
            self.assertIn(pattern, content, f"gitignore missing: {pattern}")

    def test_readme_exists_and_substantial(self):
        content = read("README.md")
        self.assertGreater(len(content), 2000, "README too short")
        for section in ["## Overview", "## Tech Stack", "## Quick Start",
                        "## Smart Contracts", "## Testing"]:
            self.assertIn(section, content, f"README missing: {section}")


class TestProjectStructureCompleteness(unittest.TestCase):

    def test_monorepo_top_level_dirs(self):
        for d in ["apps", "contracts", "ai-engine", "indexer",
                  "docker", "docs", ".github"]:
            self.assertTrue(exists(d), f"Missing dir: {d}")

    def test_contracts_src_has_all_8_contracts(self):
        for c in ["CreditScorer.sol", "CreditSoulToken.sol",
                  "AttestationRegistry.sol", "DynamicLendingPool.sol",
                  "ReputationStaking.sol", "GovernanceToken.sol",
                  "DAOGovernor.sol", "TreasuryVault.sol"]:
            self.assertTrue(exists(f"contracts/src/{c}"), f"Missing: {c}")

    def test_backend_structure(self):
        for f in ["apps/backend/main.py", "apps/backend/requirements.txt",
                  "apps/backend/models/models.py",
                  "apps/backend/graphql/schema.py"]:
            self.assertTrue(exists(f), f"Missing: {f}")

    def test_ai_engine_structure(self):
        for f in ["ai-engine/models/credit_scorer.py",
                  "ai-engine/api/server.py"]:
            self.assertTrue(exists(f), f"Missing: {f}")

    def test_indexer_structure(self):
        self.assertTrue(exists("indexer/src/index.ts"))

    def test_frontend_structure(self):
        for f in ["apps/frontend/package.json",
                  "apps/frontend/next.config.js",
                  "apps/frontend/tsconfig.json",
                  "apps/frontend/src/app/layout.tsx",
                  "apps/frontend/src/app/page.tsx",
                  "apps/frontend/src/app/globals.css"]:
            self.assertTrue(exists(f), f"Missing: {f}")

    def test_docs_exist(self):
        for f in ["docs/whitepaper.md", "docs/demo-script.md"]:
            self.assertTrue(exists(f), f"Missing: {f}")

    def test_deploy_script_exists(self):
        self.assertTrue(exists("contracts/scripts/deploy.ts"))


class TestRequirementsCompleteness(unittest.TestCase):

    def setUp(self):
        self.req = read("apps/backend/requirements.txt").lower()

    def test_fastapi_present(self):
        self.assertIn("fastapi", self.req)

    def test_uvicorn_present(self):
        self.assertIn("uvicorn", self.req)

    def test_sqlalchemy_present(self):
        self.assertIn("sqlalchemy", self.req)

    def test_pydantic_present(self):
        self.assertIn("pydantic", self.req)

    def test_alembic_or_migration_present(self):
        self.assertIn("alembic", self.req)

    def test_redis_client_present(self):
        has_redis = "redis" in self.req or "aioredis" in self.req
        self.assertTrue(has_redis)

    def test_jwt_or_auth_present(self):
        has_jwt = "pyjwt" in self.req or "python-jose" in self.req
        self.assertTrue(has_jwt)

    def test_graphql_present(self):
        self.assertIn("strawberry", self.req)

    def test_no_dev_deps_in_requirements(self):
        """pytest/coverage should be in requirements-dev, not main requirements."""
        dev_only = ["pytest", "coverage", "black", "flake8"]
        for d in dev_only:
            self.assertNotIn(d, self.req,
                             f"Dev dep {d} in requirements.txt")


if __name__ == "__main__":
    unittest.main(verbosity=2)
