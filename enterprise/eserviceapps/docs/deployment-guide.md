# Service Platform — Enterprise Deployment Guide

## Prerequisites
- Docker 24+ / Kubernetes 1.28+
- EoS Enterprise License Key
- SSO/LDAP configured (optional)

## Docker Deployment
```bash
cd enterprise/eserviceapps/docker
docker network create eos-enterprise   # once per host; all services share it
docker-compose up -d
```

## Kubernetes Deployment
```bash
cd enterprise/eserviceapps/helm
helm install eos-eserviceapps . -f values.yaml -n eos-enterprise --create-namespace
```

## Configuration
| Variable | Description | Default |
|----------|-------------|---------|
| EOS_LICENSE_KEY | Enterprise license | required |
| SSO_ENABLED | Enable SSO/SAML | false |
| LOG_LEVEL | Logging level | info |
