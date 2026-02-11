


1.Architecture

React (SPA)
   ↓
Nginx
   ↓
Django API (Docker)
   ↓
PostgreSQL (Docker / AWS RDS)

2.
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install Django and PostgreSQL dependencies
pip install django djangorestframework django-cors-headers psycopg2-binary

3.
django-admin startproject config .
python manage.py startapp posts

4. 
create PostgreSQL database:


5.
Update Django Settings (config/settings.py)

INSTALLED_APP=[
    'corsheaders',
    'posts',
    'rest_framework.authtoken',
]

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': 'postdb',
        'USER': 'postuser',
        'PASSWORD': 'yourpassword',
        'HOST': 'localhost',
        'PORT': '5432',
    }
}

to test database connection 

run this command 
python manage.py check --database default


6.
Post Model (posts/models.py)

7.
Serializers (posts/serializers.py)

8.
Views (posts/views.py)


9.
URLs (config/urls.py)

10.
Admin Configuration (posts/admin.py)

11.
10 Run Migrations and Start Server

# Apply migrations
python manage.py makemigrations
python manage.py migrate

# Create superuser
python manage.py createsuperuser

# Collect static files
python manage.py collectstatic

# Run development server
python manage.py runserver

