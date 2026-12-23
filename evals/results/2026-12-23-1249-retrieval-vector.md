# Retrieval eval: vector search / 2026-12-23 12:49

- Embedding model: nomic-embed-text:latest (digest 0a109f422b47, F16)
- Corpus: 31362232f166
- Chunking: heading-aware, max 1500 chars
- Search: exact cosine distance, no index

| Questions | n | R@1 | R@3 | R@5 | R@10 | R@20 | R@50 | MRR@50 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| All | 30 | 67% | 70% | 77% | 80% | 93% | 93% | 0.71 |
| exact_term | 15 | 80% | 80% | 87% | 93% | 100% | 100% | 0.83 |
| paraphrase | 15 | 53% | 60% | 67% | 67% | 87% | 87% | 0.59 |

## Misses (not in the top 5)

- `q8` (paraphrase, not in the top 10): How can I make requests to a Service stay within the same availability zone where they started, instead of crossing zones? Expected `services-networking/topology-aware-routing.md`, got `services-networking/ingress.md` first.
- `q11` (paraphrase, rank 17): How do I route incoming web traffic for a particular hostname and URL path to one of my services without using Ingress? Expected `services-networking/gateway.md`, got `services-networking/ingress.md` first.
- `q14` (paraphrase, rank 14): If a helper container has to keep running next to my main app for the whole life of the pod, how do I set that up so it doesn't get treated like a one-time startup step? Expected `workloads/pods/sidecar-containers.md`, got `workloads/pods/_index.md` first.
- `q15` (exact_term, rank 11): Which feature gate must be enabled for a restartPolicy to be specified on containers listed in a Pod's initContainers field? Expected `workloads/pods/sidecar-containers.md`, got `workloads/pods/pod-lifecycle.md` first.
- `q16` (paraphrase, rank 14): If I delete a pod that I can see on the API server but that runs from a file on a node, why does it keep coming back? Expected `workloads/pods/static-pods.md`, got `workloads/pods/_index.md` first.
- `q23` (paraphrase, not in the top 10): If I have several load balancer proxies running in my cluster, how do I tell Kubernetes which one should handle a given routing rule? Expected `services-networking/ingress-controllers.md`, got `services-networking/service-traffic-policy.md` first.
- `q24` (exact_term, rank 6): Which annotation should I set on an IngressClass with the value "true" to make it the default class? Expected `services-networking/ingress-controllers.md`, got `services-networking/ingress.md` first.
