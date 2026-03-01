# Running the Blood Bank Inventory System

## Prerequisites
- Python 3.x

## Setup Instructions

1. **Install Dependencies**
   Navigate to the project directory and run:
   ```bash
   pip install -r requirements.txt
   ```

2. **Initialize Database**
   Run the initialization script. This will create a local SQLite database file (`bloodbank.db`) with the required tables, a default admin account, and some sample data for testing.
   ```bash
   python init_db.py
   ```

3. **Run the Application**
   Start the Flask development server:
   ```bash
   python app.py
   ```

4. **Access the System**
   Open your browser and navigate to: http://127.0.0.1:5000/
   - **Username:** `admin`
   - **Password:** `admin123`
