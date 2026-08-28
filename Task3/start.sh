#!/bin/bash
set -euo pipefail

minikube delete

echo "1. Starting Minikube with ingress"
minikube start --addons=ingress

echo "2. Installing cert-manager"
kubectl apply -f https://github.com/cert-manager/cert-manager/releases/download/v1.21.1/cert-manager.yaml

echo "Waiting for cert-manager pods to start..."
kubectl wait --namespace cert-manager --for=condition=Available deployment --timeout=180s cert-manager cert-manager-cainjector cert-manager-webhook

echo "3. Deploying Jaeger Operator"
kubectl create namespace observability
kubectl apply -f https://github.com/jaegertracing/jaeger-operator/releases/download/v1.65.0/jaeger-operator.yaml -n observability
kubectl set image deployment/jaeger-operator -n observability kube-rbac-proxy=quay.io/brancz/kube-rbac-proxy:v0.13.1

echo "Waiting for jaeger-operator pods to start..."
kubectl wait --namespace observability --for=condition=Available deployment --timeout=180s jaeger-operator

echo "Applying Jaeger instance configuration..."
kubectl apply -f k8s/jaeger-instance.yaml

echo "4. Building and deploying services"
minikube image build -t task3-service-a:latest services/service-a/
minikube image build -t task3-service-b:latest services/service-b/

kubectl apply -f k8s/services.yaml

echo "Waiting for services to start..."
kubectl wait --namespace task3 --for=condition=Ready pod -l app=service-a --timeout=180s
kubectl wait --for=condition=Ready pod -l app=service-b --timeout=180s

echo "All components deployed"
echo "To access Jaeger UI, run:"
echo "kubectl port-forward svc/simplest-query 16686:16686"
echo "And open http://localhost:16686"

echo "To access service-a, run:"
echo "kubectl port-forward pod/service-a-775d9f666b-6qsbc 9191:8080"
echo "And open http://localhost:9191/ping"