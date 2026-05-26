from app.domain.entities.landlord_profile import LandlordProfile


def test_landlord_profile_construction():
    p = LandlordProfile(
        id=1,
        full_name="Nguyen Van A",
        phone="0900000000",
        email="a@b.vn",
        cccd="001200001234",
        date_of_birth="1990-01-01",
        gender="male",
        place_of_origin="Hanoi",
        address="Street 1",
        permanent_address="Street 1",
        house_address="123 Street",
    )
    assert p.id == 1
    assert p.full_name == "Nguyen Van A"
    assert p.permanent_address == "Street 1"
    assert p.house_address == "123 Street"


def test_landlord_profile_optional_fields():
    p = LandlordProfile(id=None, full_name="X")
    assert p.phone is None
    assert p.cccd is None
