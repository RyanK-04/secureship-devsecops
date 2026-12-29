def runPipeline() {
    stage('Checkout') {
        deleteDir()

        sh '''
            git init --object-format=sha256
            git remote add origin https://github.com/RyanK-04/secureship-devsecops.git
            git fetch --depth=1 origin main
            git checkout -B main FETCH_HEAD
            git rev-parse --short HEAD
        '''
    }

    stage('Repository Validation') {
        sh '''
            test -f README.md
            test -d application
            test -f application/requirements.txt
        '''

        echo 'Repository structure validation passed.'
    }

    stage('Test') {
        withCredentials([
            usernamePassword(
                credentialsId: 'secureship-db-credentials',
                usernameVariable: 'DB_USER',
                passwordVariable: 'DB_PASSWORD'
            )
        ]) {
            sh '''
                set -eu

                export SECRET_KEY="ci-test-secret"
                export JWT_SECRET_KEY="ci-test-jwt-secret"

                uv venv --python 3.14 .venv

                uv pip install \
                    --python .venv/bin/python \
                    -r application/requirements.txt

                export DATABASE_URL="$(.venv/bin/python -c '
from sqlalchemy.engine import URL
import os

url = URL.create(
    "postgresql+psycopg",
    username=os.environ["DB_USER"],
    password=os.environ["DB_PASSWORD"],
    host="secureship-db",
    port=5432,
    database="secureship_db",
)
print(url.render_as_string(hide_password=False))
')"

                VENV_PYTHON="$(pwd)/.venv/bin/python"

                cd application
                "$VENV_PYTHON" -m pytest -q tests
            '''
        }
    }
}

runPipeline()
return this
