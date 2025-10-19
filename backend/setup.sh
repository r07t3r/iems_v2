#!/bin/bash

# I.E.M.S Backend Setup Script
# Automated setup for development environment

set -e  # Exit on error

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Helper functions
print_success() {
    echo -e "${GREEN}✓ $1${NC}"
}

print_error() {
    echo -e "${RED}✗ $1${NC}"
}

print_info() {
    echo -e "${BLUE}ℹ $1${NC}"
}

print_warning() {
    echo -e "${YELLOW}⚠ $1${NC}"
}

# Check Python version
check_python() {
    print_info "Checking Python version..."
    if ! command -v python3 &> /dev/null; then
        print_error "Python 3 is not installed. Please install Python 3.10 or higher."
        exit 1
    fi
    
    PYTHON_VERSION=$(python3 --version | cut -d " " -f 2 | cut -d "." -f 1,2)
    REQUIRED_VERSION="3.10"
    
    if [ "$(printf '%s\n' "$REQUIRED_VERSION" "$PYTHON_VERSION" | sort -V | head -n1)" != "$REQUIRED_VERSION" ]; then
        print_error "Python $REQUIRED_VERSION or higher is required. Found $PYTHON_VERSION"
        exit 1
    fi
    
    print_success "Python $PYTHON_VERSION detected"
}

# Create virtual environment
create_venv() {
    print_info "Creating virtual environment..."
    
    if [ -d "venv" ]; then
        print_warning "Virtual environment already exists. Skipping..."
    else
        python3 -m venv venv
        print_success "Virtual environment created"
    fi
}

# Activate virtual environment
activate_venv() {
    print_info "Activating virtual environment..."
    source venv/bin/activate
    print_success "Virtual environment activated"
}

# Install dependencies
install_dependencies() {
    print_info "Installing Python dependencies..."
    pip install --upgrade pip
    pip install -r requirements.txt
    print_success "Dependencies installed"
}

# Setup environment file
setup_env() {
    print_info "Setting up environment variables..."
    
    if [ -f ".env" ]; then
        print_warning ".env file already exists. Skipping..."
        return
    fi
    
    cp .env.example .env
    
    # Generate secret keys
    SECRET_KEY=$(python3 -c 'import secrets; print(secrets.token_hex(32))')
    JWT_SECRET_KEY=$(python3 -c 'import secrets; print(secrets.token_hex(32))')
    
    # Update .env with generated keys
    if [[ "$OSTYPE" == "darwin"* ]]; then
        # macOS
        sed -i '' "s/your-secret-key-here-generate-with-secrets-token-hex/$SECRET_KEY/" .env
        sed -i '' "s/your-jwt-secret-key-here/$JWT_SECRET_KEY/" .env
    else
        # Linux
        sed -i "s/your-secret-key-here-generate-with-secrets-token-hex/$SECRET_KEY/" .env
        sed -i "s/your-jwt-secret-key-here/$JWT_SECRET_KEY/" .env
    fi
    
    print_success "Environment file created with generated keys"
    print_warning "Please update .env with your Supabase credentials!"
}

# Initialize database
init_database() {
    print_info "Initializing database..."
    
    read -p "Do you want to initialize the database? (y/n) " -n 1 -r
    echo
    
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        # Check if DATABASE_URL is set
        if grep -q "your-project.supabase.co" .env; then
            print_warning "Please update DATABASE_URL in .env before initializing database"
            return
        fi
        
        print_info "Running database migrations..."
        alembic upgrade head
        print_success "Database initialized"
    else
        print_info "Skipping database initialization"
    fi
}

# Create directory structure
create_directories() {
    print_info "Creating directory structure..."
    
    mkdir -p uploads
    mkdir -p logs
    mkdir -p alembic/versions
    
    print_success "Directories created"
}

# Run tests
run_tests() {
    print_info "Running tests..."
    
    read -p "Do you want to run tests? (y/n) " -n 1 -r
    echo
    
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        pytest -v
        print_success "Tests completed"
    else
        print_info "Skipping tests"
    fi
}

# Generate Alembic initial migration
generate_migration() {
    print_info "Generating initial database migration..."
    
    read -p "Do you want to generate initial migration? (y/n) " -n 1 -r
    echo
    
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        if [ ! -d "alembic" ]; then
            alembic init alembic
            print_success "Alembic initialized"
        fi
        
        alembic revision --autogenerate -m "Initial schema"
        print_success "Migration generated"
    else
        print_info "Skipping migration generation"
    fi
}

# Main setup flow
main() {
    echo -e "${BLUE}"
    echo "╔═══════════════════════════════════════════════╗"
    echo "║   I.E.M.S Backend Setup Script                ║"
    echo "║   Integrated Educational Management System    ║"
    echo "╚═══════════════════════════════════════════════╝"
    echo -e "${NC}"
    
    check_python
    create_venv
    activate_venv
    install_dependencies
    create_directories
    setup_env
    generate_migration
    init_database
    run_tests
    
    echo -e "\n${GREEN}"
    echo "╔═══════════════════════════════════════════════╗"
    echo "║   Setup Complete! 🎉                          ║"
    echo "╚═══════════════════════════════════════════════╝"
    echo -e "${NC}"
    
    print_info "Next steps:"
    echo "  1. Update .env with your Supabase credentials"
    echo "  2. Run: source venv/bin/activate"
    echo "  3. Run: python app.py"
    echo "  4. Visit: http://localhost:5000/health"
    echo ""
    print_info "For more information, see README.md"
}

# Run main function
main