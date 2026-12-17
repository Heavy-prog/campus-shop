pipeline {
    agent any

    parameters {
        booleanParam(name: 'RUN_CLEANUP', defaultValue: true, description: 'Remove everything after the waiting time')
        string(name: 'CLEANUP_DELAY_MINUTES', defaultValue: '30', description: 'Time to inspect the application and Grafana before cleanup')
    }
    triggers { githubPush() }
    options {
        disableConcurrentBuilds()
        buildDiscarder(logRotator(numToKeepStr: '15'))
        timeout(time: 3, unit: 'HOURS')
    }
    environment {
        REGISTRY = 'DOCKERHUB_USER'
        TAG = "v${env.BUILD_NUMBER}"
        COMPOSE_PROJECT_NAME = "shop-test-${env.BUILD_NUMBER}"
    }

    stages {
        stage('Code Fetch') {
            steps {
                sh '''
                    rm -rf reports && mkdir -p reports/functional
                    echo "Repository: $GIT_URL"
                    echo "Branch:     $GIT_BRANCH"
                    git log -1 --format='Commit:     %h by %an, %s'
                    git status --short --branch
                    echo "Checkout status: OK"
                '''
            }
        }

        stage('Code Build') {
            matrix {
                axes { axis { name 'SERVICE'; values 'catalog', 'orders', 'frontend' } }
                agent { docker { image 'python:3.12-slim'; reuseNode true } }
                stages {
                    stage('Build service') {
                        steps {
                            dir("services/${SERVICE}") {
                                sh '''
                                    export HOME="$PWD" PIP_NO_CACHE_DIR=1
                                    rm -rf .venv && python -m venv .venv
                                    .venv/bin/pip install -q -r requirements.txt -r requirements-dev.txt
                                    .venv/bin/pip check
                                    .venv/bin/python -m compileall -q *.py
                                '''
                            }
                        }
                    }
                }
            }
        }

        stage('Unit Testing') {
            matrix {
                axes { axis { name 'SERVICE'; values 'catalog', 'orders', 'frontend' } }
                agent { docker { image 'python:3.12-slim'; reuseNode true } }
                stages {
                    stage('Test service') {
                        steps {
                            dir("services/${SERVICE}") {
                                sh '.venv/bin/python -m pytest -v --junitxml=../../reports/unit-$SERVICE.xml'
                            }
                        }
                        post { always { junit "reports/unit-${SERVICE}.xml" } }
                    }
                }
            }
        }

        stage('Docker Images') {
            steps {
                script {
                    if (env.REGISTRY == 'DOCKERHUB_USER') { error 'Set REGISTRY in the Jenkinsfile to your DockerHub user name' }
                    docker.withRegistry('', 'dockerhub-creds') {
                        for (service in ['catalog', 'orders', 'frontend']) {
                            docker.build("${REGISTRY}/shop-${service}:${TAG}", "--build-arg APP_VERSION=${TAG} services/${service}").push()
                        }
                    }
                }
            }
        }

        stage('Functional Testing') {
            steps {
                sh '''
                    export HOST_UID=$(id -u)
                    docker compose build -q functional-tests
                    docker compose up -d db catalog orders frontend
                    docker compose run --rm functional-tests
                '''
            }
            post {
                failure { sh 'docker compose logs --no-color catalog orders frontend > reports/functional/services.log || true' }
                always {
                    sh 'docker compose --profile test down -v --remove-orphans || true'
                    junit allowEmptyResults: true, testResults: 'reports/functional/functional.xml'
                    publishHTML(target: [reportDir: 'reports/functional', reportFiles: 'functional.html', reportName: 'Selenium Report',
                                         keepAll: true, alwaysLinkToLastBuild: true, allowMissing: true])
                    archiveArtifacts allowEmptyArchive: true, artifacts: 'reports/functional/**'
                }
            }
        }

        stage('Kubernetes Deployment') {
            steps { sh 'bash scripts/deploy_app.sh' }
        }

        stage('Prometheus and Grafana') {
            steps { sh 'bash scripts/deploy_monitoring.sh' }
        }

        stage('Fault Recovery Check') {
            steps { sh 'bash scripts/fault_recovery.sh' }
        }

        stage('Load and Scaling Check') {
            steps { sh 'bash scripts/load_test.sh' }
            post { always { archiveArtifacts allowEmptyArchive: true, artifacts: 'reports/load/**' } }
        }

        stage('Cleanup') {
            when { expression { params.RUN_CLEANUP } }
            steps {
                echo "Waiting ${params.CLEANUP_DELAY_MINUTES} minutes before cleanup"
                sleep time: params.CLEANUP_DELAY_MINUTES.toInteger(), unit: 'MINUTES'
                sh 'bash scripts/cleanup.sh'
            }
        }
    }
}
