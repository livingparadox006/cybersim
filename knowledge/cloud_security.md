# Module 12: Cloud Security

## Cloud Computing

**Definition:** Cloud Computing is the delivery of computing services over the Internet instead of using local servers.

These services include:

- Storage
- Servers
- Databases
- Networking
- Software
- Artificial Intelligence
- Analytics

### Characteristics

- On-demand self-service
- Broad network access
- Resource pooling
- Rapid elasticity
- Measured service

### Benefits

- Lower Cost
- High Availability
- Scalability
- Disaster Recovery

## Cloud Service Models

### Three Cloud Service Models

**IaaS (Infrastructure as a Service)**

Provides:

- Virtual Machines
- Storage
- Networking
- Firewalls

Customer manages:

- Operating System
- Applications
- Security Configuration

**PaaS (Platform as a Service)**

Provides:

- Development Platform
- Runtime Environment
- Middleware
- Databases

Developers focus only on coding.

Examples:

- Google App Engine
- Azure App Service
- AWS Elastic Beanstalk

**SaaS (Software as a Service)**

Complete software delivered over the Internet. Users simply login and use it.

Examples:

- Gmail
- Microsoft 365
- Salesforce
- Zoom

## Cloud Deployment Models

**Public Cloud** — Accessible over the Internet. Examples: AWS, Azure, Google Cloud.

**Private Cloud** — Owned by a single organization. Highly secure.

**Hybrid Cloud** — Combination of Public + Private Cloud. Most companies use Hybrid Cloud.

**Multi Cloud** — Using multiple cloud providers. Example: AWS + Azure + Google Cloud.

## Cloud Threats

Major Cloud Security Threats:

- Data Breaches
- Data Loss
- Misconfigured Storage Buckets
- Weak Passwords
- Account Hijacking

## Identity and Access Management (IAM)

**What is IAM?** IAM controls:

- Authentication
- Authorization
- User Identity
- Permissions

### IAM Components

- Users
- Groups
- Roles
- Policies
- Multi-Factor Authentication (MFA)

## Cloud Security Controls

**Administrative Controls**

- Security Policies
- Employee Training
- Risk Assessment

**Technical Controls**

- Firewalls
- Encryption
- IAM
- Antivirus
- SIEM
- Logging

**Physical Controls**

- Biometric Access
- CCTV
- Security Guards
- Data Center Protection

**Additional Security Controls**

- Encryption at Rest
- Encryption in Transit
- Backup
- Disaster Recovery
- Continuous Monitoring

## AWS Security

### AWS Security Services

- IAM
- Security Groups
- AWS Shield
- AWS WAF
- GuardDuty
- CloudTrail
- Inspector
- KMS (Key Management Service)

### Best Practices

- Enable MFA
- Least Privilege
- Encrypt S3 Buckets
- Enable Logging

## Microsoft Azure Security

### Azure Security Services

- Microsoft Entra ID (formerly Azure Active Directory)
- Azure Firewall
- Microsoft Defender for Cloud
- Azure Key Vault
- Azure DDoS Protection
- Azure Monitor
- Azure Security Center interface

### Best Practices

- Enable MFA
- RBAC
- Secure Storage
- Monitor Resources

## Google Cloud Security

### Google Cloud Security Features

- Cloud IAM
- Security Command Center
- Cloud Armor
- Cloud KMS
- VPC Firewall
- Cloud Audit Logs
- BeyondCorp Zero Trust

### Best Practices

- Enable Logging
- Secure APIs
- Encrypt Data

## Shared Responsibility Model

**Cloud Provider Responsibilities**

- Physical Security
- Infrastructure
- Networking
- Hardware
- Hypervisor

**Customer Responsibilities**

- User Accounts
- Passwords
- Applications
- IAM Policies
- Data Security
- Backups
