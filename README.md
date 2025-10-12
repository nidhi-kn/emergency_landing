Folder 1 - IBMZ_datathon_ML_jupyter:
This File has complete ML for our project and can be executed directly on Jupyter , LinuxONE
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
