# this command will add nginx ingress controller to the cluster and the docker image to the cluster

kubectl apply \
-f https://raw.githubusercontent.com/kubernetes/ingress-nginx/main/deploy/static/provider/kind/deploy.yaml

kind load docker-image hivebox_f4:latest --name hivebox-cluster