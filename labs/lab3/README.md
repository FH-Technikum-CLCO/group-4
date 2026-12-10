# ShortLink – Lab 3

Group 4 | Cloud Computing | FH Technikum Wien

## App Overview

ShortLink is a cloud-based URL shortener hosted on Microsoft Azure. Users enter a long URL, generate a reusable short link and track how often the link is opened. The original URL and visit count are stored in Azure Table Storage.

## Features

- Generate unique short links from HTTP or HTTPS URLs.
- Copy and share generated links.
- Redirect visitors to the original website using HTTP 302.
- Track the number of link visits.
- Retrieve existing links and their statistics.
- Validate URLs and handle invalid or unknown links.

## How it works

1. The user enters a URL in the web interface.
2. Azure Functions validates the URL and generates a unique code.
3. Azure Table Storage stores the code, original URL and visit count.
4. Opening the generated link triggers Azure Functions, increments the counter and redirects the visitor to the original URL.
5. The user retrieves the updated statistics through the web interface.

The app uses an Azure-generated hostname. A custom domain is not required, so a generated link might be longer than an already short input URL.

## Azure Architecture

```mermaid
flowchart LR
    User[Web browser] --> Web[Azure Storage Static Website]
    User -->|REST API / short link| API[Azure Functions]
    API -->|Read and write| Table[Azure Table Storage]
    API -->|HTTP 302 redirect| User
    GitHub[GitHub Actions] -->|Terraform| Azure[Azure resources]
    GitHub -->|Publish app| API
    GitHub --> State[Remote Terraform State]
```

| Azure service | Purpose |
|---|---|
| Azure Storage Static Website | Hosts the HTML, CSS and JavaScript frontend. |
| Azure Functions | Runs the Python backend, creates links and handles redirects. |
| Azure Table Storage | Stores URLs, unique codes and visit counts. |
| Azure Blob Storage | Stores the Function App deployment package. |
| Flex Consumption Plan | Provides serverless compute for Azure Functions. |
| Resource Group | Organizes the application resources. |

## Technology Stack

- Frontend: HTML, CSS, JavaScript
- Backend: Python 3.12, Azure Functions
- Database: Azure Table Storage
- Infrastructure as Code: Terraform with remote state in Azure Blob Storage
- CI/CD: GitHub Actions with OIDC authentication

## Repository Structure

```text
labs/lab3/
├── app/       # Python backend
├── infra/     # Terraform configuration
├── web/       # Frontend
├── tests/     # Unit tests and live smoke test
└── README.md
```

## Deployment

The existing Terraform remote state is reused. GitHub Actions runs tests and Terraform checks on pull requests. After a merge into `main`, the workflow plans and applies the infrastructure, deploys the Python application and runs a live smoke test.

The GitHub environment `azure`, federated identity, Azure permissions and remote state must already be configured as described in Lecture 2. The selected region must be allowed by the subscription and support Flex Consumption. The initial region is `francecentral`.

After a successful deployment, the public website URL is available in the **Terraform Mini App** workflow summary on GitHub Actions.

## Testing

Run the local tests from the repository root:

```bash
python -m unittest discover -s labs/lab3/tests -v
```

The deployment workflow also checks the live website, API, redirect and visit counter. A successful local test does not replace a successful Azure deployment.

## Team Collaboration

ShortLink extends the existing Lab 3 Terraform setup. The intended collaboration workflow is to develop changes on a separate feature branch, review them through a pull request and merge them into `main` after successful checks. The actual merged pull request and review should be shown during the presentation.

## Demo Scope

ShortLink is a public course demo without user authentication. Do not use it for confidential URLs. Azure usage may incur charges. The existing remote state storage must not be deleted during app cleanup.
