# Mini app on Azure

Lab for the Cloud Computing course: a small app built from several Azure
services, deployed with Terraform and developed through branches and pull
requests.

## Idea

_To be decided._ Describe in one sentence what the app does.

## Architecture

_To be filled in as services are added._ List each Azure service and how it
connects to the others.

| Service | Purpose | Added by |
|---|---|---|
| Resource Group | Holds all resources of the mini app | |

## Repository layout

| Path | Content |
|---|---|
| `infra/` | Terraform code for all Azure resources |
| `../../.github/workflows/terraform-mini-app.yml` | GitHub Actions workflow that deploys it |

## Deploying

Deployment runs through GitHub Actions, the same way as lab 2. Nobody needs
to run `terraform apply` on their own computer.

| Event | What the workflow does |
|---|---|
| Pull request to `main` | Checks formatting, validates the code and shows the plan |
| Merge to `main` | Applies the plan to Azure |

The Terraform state is stored remotely in the storage account
`tfstategroup22026` (container `tfstatelabs`, file
`group-4-mini-app.tfstate`).

## Working together

1. Create your own branch from `main`: `git checkout -b my-feature`
2. Add your services in a new `.tf` file inside `infra/`.
3. Run `terraform fmt` in `infra/` so the format check passes.
4. Commit, push and open a pull request.
5. Check the plan in the pull request's workflow run.
6. A teammate reviews and merges it; the merge deploys the change.

## Use of AI

_To be filled in._ Describe exactly how the AI tools were set up and connected
to the repository, so that others could repeat it.
