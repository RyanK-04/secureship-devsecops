pipeline {
    agent any

    options {
        timestamps()
    }

    stages {
        stage('Checkout') {
            steps {
                checkout scm
                sh 'git rev-parse --short HEAD'
            }
        }

        stage('Repository Validation') {
            steps {
                sh 'test -f README.md'
                sh 'test -d application'
                sh 'test -f application/requirements.txt'
                echo 'Repository structure validation passed.'
            }
        }
    }
}
