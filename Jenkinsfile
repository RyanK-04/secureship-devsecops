pipeline {
    agent any

    options {
        timestamps()
    }

    stages {
        stage('Checkout') {
            steps {
                deleteDir()
                sh '''
                    git init --object-format=sha256
                    git remote add origin https://github.com/RyanK-04/secureship-devsecops.git
                    git fetch --depth=1 origin main
                    git checkout -B main FETCH_HEAD
                    git rev-parse --short HEAD
                '''
            }
        }

        stage('Repository Validation') {
            steps {
                sh '''
                    test -f README.md
                    test -d application
                    test -f application/requirements.txt
                '''
                echo 'Repository structure validation passed.'
            }
        }
    }
}
