# Educator Administrative Assistant

An AI-powered administrative assistant for educators to reduce their non-teaching burden. This system automates routine administrative tasks such as scheduling meetings, managing record-keeping, and generating compliance reports using LangChain and FastAPI.

## Features

### 🤖 AI-Powered Automation
- **Scheduling Management**: Intelligent meeting scheduling with conflict detection and time suggestions
- **Record Keeping**: Automated attendance tracking, grade entry, and communication logging
- **Compliance Reporting**: Generate comprehensive reports for administrative compliance
- **Agentic Workflows**: Multi-step automated workflows that handle complex administrative tasks

### 🔐 Security & Privacy
- **Data Encryption**: Sensitive data is encrypted at rest and in transit
- **Access Control**: Role-based permissions and data filtering
- **Audit Logging**: Comprehensive logging of all data access and modifications
- **Data Retention**: Configurable retention policies for different data types

### 🏫 University Integration
- **Calendar Integration**: Google Calendar API integration for meeting management
- **University APIs**: Mock integrations with university administrative systems
- **Email Notifications**: Automated email notifications for meetings and updates
- **Student Information**: Integration with student information systems

## Tech Stack

- **Backend**: FastAPI with async support
- **AI/ML**: LangChain for conversational AI and task automation
- **Database**: SQLAlchemy with PostgreSQL support
- **Authentication**: JWT-based authentication with bcrypt password hashing
- **Security**: Data encryption, access control, and audit logging
- **Testing**: Pytest with comprehensive test coverage
- **Deployment**: Docker containerization with Nginx reverse proxy

## Quick Start

### Prerequisites

- Python 3.11+
- PostgreSQL 15+ (or SQLite for development)
- OpenAI API key
- Docker and Docker Compose (for containerized deployment)

### Installation

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd educator-administrative-assistant
   ```

2. **Set up environment variables**
   ```bash
   cp env.example .env
   # Edit .env with your configuration
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Set up the database**
   ```bash
   # For SQLite (development)
   python -c "from app.models.database import Base, engine; Base.metadata.create_all(bind=engine)"
   
   # For PostgreSQL (production)
   # Create database and run migrations
   ```

5. **Run the application**
   ```bash
   uvicorn app.main:app --reload
   ```

### Docker Deployment

1. **Build and run with Docker Compose**
   ```bash
   docker-compose up -d
   ```

2. **Access the application**
   - API Documentation: http://localhost/docs
   - Health Check: http://localhost/health

## API Documentation

### Authentication

All API endpoints (except `/auth/register` and `/auth/login`) require authentication via JWT tokens.

```bash
# Register a new educator
curl -X POST "http://localhost/auth/register" \
  -H "Content-Type: application/json" \
  -d '{
    "email": "educator@university.edu",
    "name": "Dr. Jane Smith",
    "department": "Computer Science",
    "position": "Assistant Professor",
    "password": "securepassword"
  }'

# Login
curl -X POST "http://localhost/auth/login" \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=educator@university.edu&password=securepassword"
```

### Scheduling

```bash
# Schedule a meeting
curl -X POST "http://localhost/scheduling/meetings" \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Department Meeting",
    "description": "Weekly department sync",
    "start_time": "2024-01-15T14:00:00",
    "duration_minutes": 60,
    "location": "Conference Room A",
    "meeting_type": "department_meeting",
    "attendees": ["colleague@university.edu"]
  }'

# Check for conflicts
curl -X POST "http://localhost/scheduling/conflicts/check" \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{
    "start_time": "2024-01-15T14:00:00",
    "end_time": "2024-01-15T15:00:00"
  }'
```

### Record Keeping

```bash
# Create attendance record
curl -X POST "http://localhost/records/attendance" \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{
    "course_code": "CS101",
    "class_date": "2024-01-15T10:00:00",
    "student_id": "STU001",
    "student_name": "John Doe",
    "attendance_status": "Present",
    "notes": "On time"
  }'

# Create grade record
curl -X POST "http://localhost/records/grades" \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{
    "course_code": "CS101",
    "assignment_name": "Midterm Exam",
    "student_id": "STU001",
    "student_name": "John Doe",
    "points_earned": 85.0,
    "points_possible": 100.0,
    "feedback": "Good work"
  }'
```

### Compliance Reporting

```bash
# Generate attendance summary
curl -X POST "http://localhost/compliance/reports/attendance-summary?course_code=CS101" \
  -H "Authorization: Bearer <token>"

# Generate grade distribution
curl -X POST "http://localhost/compliance/reports/grade-distribution?course_code=CS101" \
  -H "Authorization: Bearer <token>"

# Generate custom report
curl -X POST "http://localhost/compliance/reports" \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{
    "report_type": "student_progress",
    "title": "Student Progress Report",
    "parameters": {"course_code": "CS101"}
  }'
```

### Workflows

```bash
# Start meeting scheduling workflow
curl -X POST "http://localhost/workflows/meeting-scheduling" \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Team Meeting",
    "start_time": "2024-01-15T14:00:00",
    "duration_minutes": 60,
    "meeting_type": "department_meeting",
    "attendees": ["colleague@university.edu"]
  }'

# Start attendance tracking workflow
curl -X POST "http://localhost/workflows/attendance-tracking" \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{
    "course_code": "CS101",
    "class_date": "2024-01-15T10:00:00",
    "attendance_records": [
      {
        "student_id": "STU001",
        "student_name": "John Doe",
        "attendance_status": "Present"
      }
    ]
  }'
```

## Configuration

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `OPENAI_API_KEY` | OpenAI API key for LangChain | Required |
| `DATABASE_URL` | Database connection string | `sqlite:///./admin_assistant.db` |
| `SECRET_KEY` | JWT secret key | Required |
| `DEBUG` | Debug mode | `False` |
| `GOOGLE_CALENDAR_CREDENTIALS_FILE` | Path to Google Calendar credentials | Optional |
| `UNIVERSITY_API_BASE_URL` | University API base URL | Optional |
| `SMTP_SERVER` | SMTP server for email | Optional |

### Security Configuration

The system includes comprehensive security measures:

- **Data Encryption**: All sensitive data is encrypted using Fernet encryption
- **Access Control**: Role-based permissions (admin, educator, student)
- **Audit Logging**: All data access and modifications are logged
- **Data Masking**: Sensitive data is masked based on user roles
- **Input Validation**: All user inputs are validated and sanitized
- **Rate Limiting**: API endpoints are rate-limited to prevent abuse

## Testing

Run the test suite:

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=app --cov-report=html

# Run specific test categories
pytest -m unit
pytest -m integration
```

## Deployment

### Production Deployment

1. **Set up production environment variables**
2. **Configure SSL certificates**
3. **Set up database backups**
4. **Configure monitoring and logging**
5. **Deploy using Docker Compose**

### Monitoring

- Health checks available at `/health`
- Comprehensive logging with structured log format
- Audit logs for security compliance
- Performance metrics via FastAPI middleware

## Development

### Project Structure

```
app/
├── api/                 # FastAPI route handlers
├── chains/              # LangChain chains for AI tasks
├── models/              # Database models
├── workflows/           # Agentic workflows
├── integrations/        # External API integrations
├── security.py          # Security utilities
├── config.py            # Configuration management
└── main.py              # FastAPI application

tests/                   # Test suite
├── conftest.py          # Test configuration
├── test_auth.py         # Authentication tests
├── test_scheduling.py   # Scheduling tests
├── test_recordkeeping.py # Record keeping tests
├── test_compliance.py   # Compliance tests
└── test_workflows.py    # Workflow tests
```

### Adding New Features

1. **Create LangChain chains** in `app/chains/`
2. **Add API endpoints** in `app/api/`
3. **Create workflows** in `app/workflows/`
4. **Add tests** in `tests/`
5. **Update documentation**

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests for new functionality
5. Ensure all tests pass
6. Submit a pull request

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Support

For support and questions:
- Create an issue in the repository
- Check the API documentation at `/docs`
- Review the test cases for usage examples

## Roadmap

- [ ] Real-time notifications via WebSocket
- [ ] Mobile application
- [ ] Advanced analytics dashboard
- [ ] Integration with more university systems
- [ ] Multi-language support
- [ ] Advanced AI features (natural language processing for reports)
