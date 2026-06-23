pipeline {
    agent any

    environment {
        COMPOSE_PROJECT_NAME = "entrega3"
    }

    stages {
        stage('Checkout') {
            steps {
                checkout scm
            }
        }

        stage('Build') {
            steps {
                sh 'docker compose build --no-cache'
            }
        }

        stage('Deploy local') {
            steps {
                sh 'docker compose up -d'
            }
        }

        stage('Esperar disponibilidad') {
            steps {
                sh '''
                    echo "Esperando al servicio web..."
                    for i in $(seq 1 30); do
                        if curl -sf http://localhost:5000/login > /dev/null 2>&1; then
                            echo "Servicio disponible (intento $i)"
                            exit 0
                        fi
                        echo "Intento $i/30 — esperando 3s..."
                        sleep 3
                    done
                    echo "ERROR: la aplicación no respondió en 90 segundos"
                    exit 1
                '''
            }
        }

        stage('Tests HTTP') {
            steps {
                sh '''
                    CODE=$(curl -s -o /dev/null -w "%{http_code}" http://localhost:5000/login)
                    echo "GET /login → HTTP $CODE"
                    [ "$CODE" = "200" ] || { echo "FALLO: se esperaba 200"; exit 1; }

                    CODE=$(curl -s -o /dev/null -w "%{http_code}" http://localhost:5000/dashboard)
                    echo "GET /dashboard (sin sesión) → HTTP $CODE"
                    [ "$CODE" = "302" ] || { echo "FALLO: se esperaba 302"; exit 1; }

                    CODE=$(curl -s -o /dev/null -w "%{http_code}" http://localhost:5000/salas)
                    echo "GET /salas (sin sesión) → HTTP $CODE"
                    [ "$CODE" = "302" ] || { echo "FALLO: se esperaba 302"; exit 1; }
                '''
            }
        }

        stage('Deploy a Render') {
            when {
                branch 'main'
            }
            steps {
                withCredentials([string(credentialsId: 'RENDER_DEPLOY_HOOK', variable: 'HOOK')]) {
                    sh '''
                        echo "Triggering deploy en Render..."
                        curl -s --fail "$HOOK" -X POST \
                             -H "Content-Type: application/json" \
                             -d '{"clearCache": false}'
                        echo "Deploy iniciado."
                    '''
                }
            }
        }
    }

    post {
        always {
            sh 'docker compose down -v || true'
        }
        failure {
            sh 'docker compose logs || true'
        }
        success {
            echo 'Pipeline completado. Aplicación desplegada en Render.'
        }
    }
}
