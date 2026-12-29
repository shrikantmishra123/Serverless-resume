# Serverless Cloud Resume

A resume website served over HTTPS with a serverless page-view counter and automated deployments. The name, experience and links are **sample content**: replace them with your own before sharing the site.

## Cost: read this first

**This project is not guaranteed to be free.** AWS pricing, account eligibility, regions, usage, free allowances and promotions change. An AWS account may require identity and payment verification. Review the [AWS Free Tier](https://aws.amazon.com/free/), [CloudFront pricing](https://aws.amazon.com/cloudfront/pricing/), [S3](https://aws.amazon.com/s3/pricing/), [API Gateway](https://aws.amazon.com/api-gateway/pricing/), [Lambda](https://aws.amazon.com/lambda/pricing/), [DynamoDB](https://aws.amazon.com/dynamodb/pricing/), [CloudWatch](https://aws.amazon.com/cloudwatch/pricing/) and [GitHub Actions billing](https://docs.github.com/en/billing/concepts/product-billing/github-actions) for your account **before** deploying. AWS resources and GitHub Actions minutes may incur charges, including after promotional credits or free allowances expire. CloudFront invalidations can also incur charges. This Terraform configuration does not automatically select a CloudFront flat-rate plan; check the actual plan and prices in your AWS account.

AWS currently advertises an account-level Free plan for eligible new customers that closes after six months or exhaustion of credits unless upgraded; service availability is limited. Account plans and CloudFront pricing plans are separate, and free-plan availability can vary. Verify that every required service is available for your account before proceeding. On a paid plan usage above allowances can cost money. A custom domain is optional and usually costs extra, so this project uses the free CloudFront domain and certificate.

The public API can be called by anyone, including bots. API Gateway throttling reduces bursts but is **not a spending cap**, bot protection, or a guarantee against charges. Other account usage shares free allowances. Create a low-amount [AWS Budget alert](https://docs.aws.amazon.com/cost-management/latest/userguide/budgets-managing-costs.html) and enable billing notifications; alerts can be delayed and do not stop charges. Monitor Billing and Cost Explorer, and remove resources when finished. Do not deploy if any possibility of charges is unacceptable.

## Architecture

```text
Browser -- HTTPS --> CloudFront -- private access --> S3 (HTML, CSS, JS)
                        |
                        +-- POST /api/visits --> API Gateway --> Lambda --> DynamoDB

GitHub push --> Actions tests --> OIDC short-lived role --> S3 + Lambda + CloudFront invalidation
Terraform (run locally) --> creates the AWS infrastructure and GitHub deploy role
```

- **S3 + CloudFront:** S3 stores static files without public access. CloudFront serves them globally over HTTPS using origin access control. Only that distribution can read the bucket.
- **API Gateway + Lambda:** CloudFront forwards `/api/visits` to an HTTP API and does not cache it. Lambda handles each POST without a server to maintain. The API endpoint is also publicly reachable directly; it is not protected by CloudFront.
- **DynamoDB:** One item is updated atomically, so concurrent increments do not overwrite each other. On-demand billing avoids reserved capacity.
- **GitHub Actions + OIDC:** pull requests run checks; pushes to `main` and manual runs on `main` deploy application code after checks pass. OIDC exchanges GitHub identity for temporary AWS credentials, avoiding long-lived AWS keys in GitHub. The role is restricted to this repository and branch and can only deploy to this project's resources.
- **Terraform:** defines the infrastructure reproducibly. Infrastructure changes are validated in CI but **not automatically applied**; review and apply them locally. CI uploads Lambda code directly, so the next Terraform apply after a Lambda change may upload the same code again.

The counter counts successful page-load requests, **not unique visitors**. Refreshes, retries, bots and direct API calls can increase it. It collects no names or IP addresses in the application, although AWS services may process request metadata; consider your own privacy notice and applicable laws.

## Project structure

```text
.
├── site/
│   ├── index.html       # Resume content and links
│   ├── styles.css       # Responsive visual design
│   ├── config.js        # Same-origin counter URL
│   └── script.js        # Page year and counter request
├── api/handler.py       # Lambda counter function
├── tests/test_handler.py # Counter unit test with mocked DynamoDB
├── infra/
│   ├── versions.tf      # Terraform providers and region
│   ├── variables.tf     # Inputs and validation
│   ├── main.tf          # Site, CDN, API, function and database
│   ├── github.tf        # OIDC provider and scoped deploy role
│   ├── outputs.tf       # Values needed for setup
│   └── terraform.tfvars.example
└── .github/workflows/deploy.yml # Test and deploy workflow
```

## 1. Personalize and preview

Edit `site/index.html`: replace Alex Morgan, job titles, experience, projects, contact email, GitHub and LinkedIn links, and page title/description. Edit `site/styles.css` for colors and layout. The sample project blocks are not links until you add real URLs. Do not publish personal contact details you do not want public.

Open `site/index.html` directly in a browser. The counter shows unavailable in this local preview because the AWS API does not exist locally. The deployed page calls `/api/visits` on the same CloudFront domain.

## 2. Prerequisites

1. A GitHub repository containing this project with `main` as its default branch. The workflow and role are configured for `main`; if you change the branch, update both the workflow and `github_branch` in Terraform.
2. An AWS account, an administrator or appropriately privileged bootstrap identity, and [AWS CLI](https://docs.aws.amazon.com/cli/latest/userguide/getting-started-install.html) configured with credentials (`aws configure` or your organization's SSO). Verify with `aws sts get-caller-identity`. Protect your AWS account with MFA.
3. [Terraform](https://developer.hashicorp.com/terraform/install) 1.5 or later, Python 3, Node.js, and `zip`. CI uses GitHub-hosted Linux runners.
4. Choose a globally unique, lowercase S3 bucket name, 3-40 characters, containing only letters, numbers, and hyphens. The account must be allowed to create the requested resources.

## 3. Create the infrastructure

From the repository root:

```sh
cp infra/terraform.tfvars.example infra/terraform.tfvars
```

Edit `infra/terraform.tfvars`: set your bucket name, AWS region, and exact GitHub repository (`owner/repo`). The sample uses `us-east-1`. If your AWS account already has an IAM OIDC provider for `token.actions.githubusercontent.com`, add `create_github_oidc_provider = false`; IAM permits only one provider per URL per account. Do not delete an existing shared provider.

```sh
cd infra
terraform init
terraform plan
terraform apply
terraform output
```

Read the plan and approve only after checking costs. CloudFront creation can take several minutes. `terraform apply` creates the AWS resources, but the site will not be available until files are uploaded by the workflow below. If a prior partial apply failed, inspect the error and rerun `terraform plan`; do not blindly recreate resources.

Terraform stores state **locally** in `infra/terraform.tfstate`. State can contain sensitive metadata: keep it private, back it up securely, and never commit it. The included `.gitignore` excludes state and personal variable files. For teams, configure an appropriately secured remote state backend and locking separately. Keep the same state and variable values for future updates or destruction.

## 4. Enable deployment

In GitHub, open **Settings → Secrets and variables → Actions → Variables** and add these repository variables from `terraform output`:

| GitHub variable | Value |
| --- | --- |
| `AWS_ROLE_ARN` | `terraform output -raw github_role_arn` |
| `AWS_REGION` | Your `aws_region`, for example `us-east-1` |
| `S3_BUCKET` | `terraform output -raw bucket_name` |
| `CLOUDFRONT_DISTRIBUTION_ID` | `terraform output -raw distribution_id` |
| `LAMBDA_FUNCTION_NAME` | `terraform output -raw lambda_function_name` |

These are identifiers rather than AWS access keys. Do not put credentials in the repository. Push to `main` after adding the variables, or open **Actions → Test and deploy → Run workflow** and select `main`. The first workflow runs may fail if pushed before these variables exist; rerun them after configuration. The deploy role trust policy checks the exact repository and branch. Protect `main` with GitHub branch protection; anyone who can push there can deploy.

After the deploy succeeds, open the URL from `terraform output -raw website_url`. A successful load displays the visit count in the footer. Reload to increment it. CloudFront invalidation and propagation may take a little time. The Lambda function's execution logs are in CloudWatch and retained for seven days.

## 5. Develop and verify

```sh
python3 -m unittest discover -s tests -v
node --check site/script.js
node --check site/config.js
cd infra && terraform validate
```

Pull requests run the checks without AWS credentials and do not deploy. Once merged, the workflow uploads `site/`, updates the Lambda package, and invalidates CloudFront. `aws s3 sync --delete` removes files from the site bucket that are no longer in `site/`; dedicate this bucket to the project. Test the live endpoint with `curl -X POST "$(terraform -chdir=infra output -raw website_url)/api/visits"` (this increments the count). A `429` indicates throttling; wait and retry. If the count is unavailable, inspect the browser network response and Lambda CloudWatch logs, confirm the deploy succeeded, and check API Gateway throttling and permissions.

Changing infrastructure requires `terraform plan` and `terraform apply` from `infra/` using the same state. Keep generated Terraform lock file under version control so local and CI provider versions match.

## 6. Remove everything

Empty the dedicated bucket first, then destroy with the **same Terraform state and variables**:

```sh
aws s3 rm "s3://$(terraform -chdir=infra output -raw bucket_name)" --recursive
terraform -chdir=infra destroy
```

Review and confirm the destroy plan. This permanently deletes the counter and site. A GitHub OIDC provider created by this project is also destroyed; set `create_github_oidc_provider = false` before initial deployment when sharing an existing provider, and avoid attaching unrelated roles to a provider managed here. Remove the GitHub variables and check the AWS console and billing dashboard for remaining resources and charges. State backups and GitHub logs may remain separately.