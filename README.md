# Campus Shop

A small shop made of three Python services and a PostgreSQL database, delivered by a Jenkins pipeline to Kubernetes (Minikube) and monitored with Prometheus and Grafana.

| Service | Port | Job | Talks to |
|---|---|---|---|
| frontend | 5000 | Web pages | catalog, orders |
| catalog | 5001 | Products and stock | PostgreSQL |
| orders | 5002 | Takes orders, reserves stock | catalog, PostgreSQL |

## Server setup

Use an Amazon Linux 2023 x86_64 EC2 instance with 2 vCPUs, 8 GB of memory and a 40 GB disk.

1. Open port 8080 to everyone, because GitHub must reach the webhook. Open 22, 30080 (shop), 30090 (Prometheus) and 30300 (Grafana) to your own IP only.
2. Copy `scripts/setup_ec2.sh` to the server and run `sudo bash setup_ec2.sh`.
3. Open `http://<server>:8080`, finish the Jenkins wizard and install the plugins git, github, workflow-aggregator, docker-workflow, junit and htmlpublisher.
4. Add a "Username with password" credential with the ID `dockerhub-creds`, using a Docker Hub access token as the password.
5. Set `REGISTRY` in the `Jenkinsfile` to your Docker Hub user name.
6. Create a Pipeline job: "Pipeline script from SCM", this repository, branch `main`, trigger "GitHub hook trigger for GITScm polling".
7. In the GitHub repository add a webhook to `http://<server>:8080/github-webhook/` with content type `application/json`.

## Pipeline

Code Fetch, Code Build, Unit Testing, Docker Images, Functional Testing, Kubernetes Deployment, Prometheus and Grafana, Fault Recovery Check, Load and Scaling Check, Cleanup. A failed stage stops the ones after it.

To demonstrate a rolling update, run one build with `RUN_CLEANUP` off, then push a change. The next build updates the running shop and fails if any request fails during the update. A change to the database Deployment restarts the only database pod, so that update does interrupt the shop.

To bring the last good version back after a cleanup or a server restart, run `scripts/go_online.sh` as the `jenkins` user.

## Unit tests

    cd services/catalog
    pip install -r requirements.txt -r requirements-dev.txt
    pytest
