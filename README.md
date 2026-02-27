# MTP Generator SaaS

AI-powered Micro Teaching Plan (MTP) and Scheme of Work (SOW) generator web application.

## 🚀 Features

- **MTP Generator**: Upload CIS and SOW documents to generate detailed Micro Teaching Plans
- **SOW Generator**: Create Scheme of Work documents from Course Information Sheets
- **AI-Powered**: Uses Groq LLM for intelligent content generation
- **User Authentication**: Secure registration, login, and profile management
- **Usage Tracking**: Monitor generation usage per user
- **Export Options**: Download in Markdown (.md) and Word (.docx) formats
- **Beautiful UI**: Modern, responsive design with Tailwind CSS

## 📋 Tech Stack

- **Backend**: Django 5.x
- **Frontend**: Tailwind CSS + HTMX + Alpine.js
- **Database**: SQLite (development) / PostgreSQL (production)
- **Authentication**: Django Allauth
- **LLM**: Groq API (Llama 3.3 70B)
- **Document Generation**: python-docx

## 🛠️ Quick Start

### 1. Clone and Setup

```bash
cd mtp_generator_saas

# Run setup script
python run.py setup
```

This will:
- Create a virtual environment
- Install dependencies
- Run database migrations
- Create a superuser account

### 2. Configure Environment

Create a `.env` file in the project root:

```env
DEBUG=True
SECRET_KEY=your-secret-key-change-in-production
GROQ_API_KEY=your-groq-api-key-here
```

Get your Groq API key from: https://console.groq.com

### 3. Run the Server

```bash
python run.py
```

Or manually:

```bash
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
python manage.py runserver
```

Visit: http://localhost:8000

## 📁 Project Structure

```
mtp_generator_saas/
├── config/                 # Django configuration
│   ├── settings/
│   │   ├── base.py        # Base settings
│   │   ├── development.py # Dev settings
│   │   └── production.py  # Prod settings
│   ├── urls.py            # URL routing
│   └── wsgi.py
├── apps/
│   ├── users/             # User authentication & profiles
│   ├── generator/         # MTP/SOW generation
│   ├── billing/           # Stripe integration (Phase 2)
│   └── dashboard/         # Admin analytics
├── core/
│   └── llm/               # LLM service (Groq)
├── templates/             # HTML templates
├── static/                # CSS, JS, images
├── media/                 # User uploads
├── requirements.txt
├── manage.py
└── run.py                 # Development runner
```

## 🔧 Configuration

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `DEBUG` | Debug mode | `True` |
| `SECRET_KEY` | Django secret key | Required |
| `GROQ_API_KEY` | Groq API key for LLM | Required |
| `DATABASE_URL` | Database URL | SQLite |

### Subscription Tiers

| Tier | MTPs/month | SOWs/month | Price |
|------|------------|------------|-------|
| Free | 3 | 3 | $0 |
| Pro | 50 | 50 | $19 |
| Enterprise | Unlimited | Unlimited | $99 |

## 📖 Usage

### Generate MTP

1. Log in to your account
2. Go to Generator page
3. Upload CIS and SOW files (.docx, .md, or .txt)
4. Fill in optional settings (lecturer name, venue, etc.)
5. Click "Generate MTP"
6. Download the generated document

### Generate SOW

1. Log in to your account
2. Go to Generator page, select "SOW Generator" tab
3. Upload CIS file
4. Fill in semester and department info
5. Click "Generate SOW"
6. Download the generated document

## 🔒 Security

- CSRF protection enabled
- Secure password hashing
- Session security
- File upload validation
- Rate limiting ready (Phase 2)

## 🚀 Deployment

### Railway (Recommended)

1. Push code to GitHub
2. Connect to Railway
3. Add environment variables
4. Deploy

### Manual

```bash
# Set production settings
export DJANGO_SETTINGS_MODULE=config.settings.production
export DATABASE_URL=postgres://...
export SECRET_KEY=your-production-secret

# Collect static files
python manage.py collectstatic

# Run with gunicorn
gunicorn config.wsgi:application
```

## 📅 Development Phases

- [x] **Phase 1**: Core Web App (Complete)
  - Django project structure
  - User authentication
  - MTP/SOW generation
  - Beautiful UI with Tailwind

- [ ] **Phase 2**: Payments & Subscriptions
  - Stripe integration
  - Subscription management
  - Usage limits

- [ ] **Phase 3**: Admin Dashboard
  - Analytics
  - User management
  - Payment tracking

- [ ] **Phase 4**: Polish & Security
  - Rate limiting
  - Email notifications
  - Security audit

- [ ] **Phase 5**: Deployment
  - Production deployment
  - Monitoring
  - Documentation

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Submit a pull request

## 📄 License

MIT License - feel free to use for your own projects.

---

Built with ❤️ using Django and AI
# mtp_generator_saas
