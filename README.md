Folder 1 - IBMZ_datathon_ML_jupyter:
This File has complete ML for our project and can be executed directly on Jupyter , LinuxONE

Run Jupyter File : IBMz_Run.ipynb

You can tweak/Edit the input values in main function and the input values are :
if __name__ == "__main__":
    # Example 1: Emergency landing near Bangalore
    results = emergency_landing_recommender(
        aircraft_type="A320",
        fuel_left=5000.0,
        fuel_unit="kg",
        lat=12.9716,  # Bangalore
        lon=77.5946,
        altitude_ft=35000.0,
        topk=10,
        require_lights=False,
        include_weather=True
    )

Folder 2 -ibmz_datathon_2025:
This folder is to execute complete front-end and back-end using Flask
Create a .env file in the root directory of the project and add the following line:
DATABASE_URL='postgresql://neondb_owner:npg_gmXONFzK93ZR@ep-bold-truth-a12zfkza-pooler.ap-southeast-1.aws.neon.tech/neondb?sslmode=require&channel_binding=require'
GOOGLE_API_KEY='AIzaSyCawCBx7WWrO8bdl1R0W-y8CC3Vpbz8e3U'


Download all the requirments :

For ML:

tensorflow
pandas==2.2.2
numpy==2.0.1
scikit-learn==1.5.1
requests==2.32.3
tqdm==4.66.4
fastapi==0.111.0
uvicorn[standard]==0.30.0

 For website

alembic==1.16.5
bcrypt==4.3.0
blinker==1.9.0
certifi==2025.8.3
cffi==1.16.0
charset-normalizer==3.4.3
click==8.2.1
colorama==0.4.6
cryptography==45.0.7
Flask==3.1.2
Flask-Bcrypt==1.0.1
Flask-Login==0.6.3
Flask-Migrate==4.1.0
Flask-SQLAlchemy==3.1.1
greenlet==3.2.4
gunicorn==23.0.0
idna==3.10
itsdangerous==2.2.0
Jinja2==3.1.6
Mako==1.3.10
MarkupSafe==3.0.2
packaging==25.0
phonenumbers==9.0.15
psycopg2-binary==2.9.11
pyasn1==0.6.1
pycparser==2.23
pyotp==2.9.0
pyparsing==3.2.3
python-dotenv==1.1.1
pytz==2025.2
requests==2.32.5
rpds-py==0.25.1
six==1.17.0
smmap==5.0.2
SQLAlchemy==2.0.43
tenacity==9.1.2
toml==0.10.2
tornado==6.5.1
typing_extensions==4.14.0
tzdata==2025.2
urllib3==2.4.0
Werkzeug==3.1.3

Run main.py and open the link.
For Login IN:
UserID:1000
Password:12345678
