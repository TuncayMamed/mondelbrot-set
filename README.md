# E-Commerce Website

A complete e-commerce website built with Python Flask, featuring both frontend and backend functionality.

## Features

### Customer Features
- User registration and authentication
- Product browsing with search and filtering
- Shopping cart functionality
- Order placement and tracking
- User profile management

### Admin Features
- Dashboard with sales statistics
- Product management (add, edit, delete)
- Order management (update status)
- Customer management

### Technical Features
- SQLite database for data storage
- Secure password hashing
- Session management
- Responsive design with Bootstrap
- Real-time cart updates

## Installation

1. Clone the repository
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Run the application:
   ```bash
   python app.py
   ```
4. Visit `http://localhost:5000` in your browser

## Default Admin Account

- Username: `admin`
- Password: `admin123`

## Project Structure

```
/workspace/
├── app.py                 # Main Flask application
├── requirements.txt       # Python dependencies
├── database.db           # SQLite database (created automatically)
├── static/
│   ├── style.css         # Custom CSS styles
│   └── uploads/          # Product images
└── templates/            # HTML templates
    ├── base.html         # Base template
    ├── index.html        # Home page
    ├── products.html     # Products listing
    ├── product_detail.html # Product detail page
    ├── register.html     # Registration page
    ├── login.html        # Login page
    ├── cart.html         # Shopping cart
    ├── checkout.html     # Checkout page
    ├── order_success.html # Order confirmation
    ├── profile.html      # User profile
    └── admin/            # Admin templates
        ├── dashboard.html
        ├── products.html
        ├── add_product.html
        ├── edit_product.html
        └── orders.html
```

## Database Schema

The application uses SQLite with the following tables:
- `users`: Stores user information
- `products`: Stores product details
- `orders`: Stores order information
- `order_items`: Stores individual items in orders

## Security Features

- Passwords are hashed using Werkzeug's security functions
- Session-based authentication
- Input validation and sanitization
- SQL injection prevention through parameterized queries

## Responsive Design

The website is built with Bootstrap and is fully responsive on mobile, tablet, and desktop devices.