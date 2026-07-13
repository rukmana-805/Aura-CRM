from app.database import SessionLocal, engine, Base
from app.models import HCP, Material

def seed_database():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)

    db = SessionLocal()

    try:
        hcps = [
            HCP(
                name="Dr. John Smith", 
                specialty="Oncology", 
                clinic="Mayo Clinic", 
                email="john.smith@mayoclinic.org", 
                phone="+1-555-0199"
            ),
            HCP(
                name="Dr. Sarah Connor", 
                specialty="Cardiology", 
                clinic="City Heart Hospital", 
                email="s.connor@cityheart.com", 
                phone="+1-555-0142"
            ),
            HCP(
                name="Dr. Robert Chen", 
                specialty="Pediatrics", 
                clinic="St. Jude Children's Hospital", 
                email="robert.chen@stjude.org", 
                phone="+1-555-0177"
            ),
            HCP(
                name="Dr. Emily Taylor", 
                specialty="Neurology", 
                clinic="Neuromed Center", 
                email="emily.taylor@neuromed.com", 
                phone="+1-555-0163"
            ),
            HCP(
                name="Dr. David Miller", 
                specialty="Endocrinology", 
                clinic="Diabetes & Care Clinic", 
                email="david.miller@diabetescare.com", 
                phone="+1-555-0185"
            )
        ]

        materials = [
            Material(name="Product X Brochure", type="material", stock=100),
            Material(name="Oncology Clinical Trial Phase III updates PDF", type="material", stock=50),
            Material(name="Cardiovascular Guidelines", type="material", stock=80),
            Material(name="Vaxicor Brochure", type="material", stock=150),
            Material(name="Neuro-regen Study Findings Booklet", type="material", stock=60),
            
            Material(name="Capsule A", type="sample", stock=200),
            Material(name="Cardiovax Samples", type="sample", stock=120),
            Material(name="OncoBoost Samples", type="sample", stock=90),
            Material(name="Neurorax Liquid Samples", type="sample", stock=110),
            Material(name="Glucotrol Injections Samples", type="sample", stock=75)
        ]

        db.bulk_save_objects(hcps)
        db.bulk_save_objects(materials)
        db.commit()
        print("Database successfully seeded with mock HCPs and Materials!")

    except Exception as e:
        db.rollback()
        print(f"Error seeding database: {e}")
    finally:
        db.close()

if __name__ == "__main__":
    seed_database()
