# ShortLink – Lab 3

Group 4 | Cloud Computing | FH Technikum Wien

## App Overview

ShortLink is a cloud-based URL shortener hosted on Microsoft Azure. Users enter a long URL, generate a reusable short link and track how often the link is opened. The original URL and visit count are stored in Azure Table Storage.

## Features

- Generate unique short links from HTTP or HTTPS URLs.
- Copy and share generated links, including locally generated QR codes.
- Download a high-resolution QR code as a PNG file.
- Switch between light and dark themes with a saved preference.
- Use the responsive interface on phones, tablets and desktop computers.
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

## QR codes and privacy

The browser generates a QR code from the same short URL shown in the result card, including the Azure Functions hostname and /api/r/ route. Scanning the code follows the existing redirect and increments the same visit counter. Creating or downloading a QR code does not increment visits. Camera previews or automated requests to the redirect URL may count as visits.

QRCode.js (MIT license, source: https://github.com/davidshimjs/qrcodejs) is bundled inside index.html with its license and source blob identifier. The browser renders the matrix to a black-and-white canvas with a four-module quiet zone and exports PNG locally. No external QR service, CDN, additional Azure resources or backend packages are required. The single HTML file preserves the existing Terraform upload and API URL substitution.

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

### Browser and QR tests

Install optional test-only dependencies in a local virtual environment:

```bash
python -m pip install playwright opencv-python numpy
python -m playwright install chromium
python -m unittest discover -s labs/lab3/tests -v
```

The browser tests use a mocked HTTP API, independently decode the downloaded PNG with OpenCV, check its filename and payload, follow the decoded URL, check the counter, verify theme persistence and check for horizontal overflow at 320, 390, 768 and 1440 pixels. The backend regression tests separately exercise the real domain logic using an in-memory store. Without optional dependencies the browser tests explicitly skip. The existing CI workflow is unchanged and does not install these optional dependencies. A real smartphone scan and deployed Azure smoke test are separate checks.

## AI-assisted development

ChatGPT was connected using the GitHub plugin in ChatGPT settings. The group authorized repository access through GitHub. ChatGPT read the main branch, reviewed the existing source and deployment workflow, and proposed a plan for Issue #4. After the group approved the revised design and implementation, ChatGPT created the feature branch ai/shortlink-qr from main and committed the frontend, tests and documentation through the GitHub connection. The group retains responsibility for reviewing the changes, approving pull request creation and merging. No credentials were shared in the conversation or added to source code.

Test results must distinguish executed tests from skipped or pending tests. The live site is not updated until the existing main-branch deployment runs.

## Team Collaboration

ShortLink extends the existing Lab 3 Terraform setup. The intended collaboration workflow is to develop changes on a separate feature branch, review them through a pull request and merge them into `main` after successful checks. The actual merged pull request and review should be shown during the presentation.

## Demo Scope

ShortLink is a public course demo without user authentication. Do not use it for confidential URLs. Azure usage may incur charges. The existing remote state storage must not be deleted during app cleanup.
