package class11;

/** DECORATOR PATTERN — Concrete Decorator. Reserves a parking slot. */
public class ParkingExtra extends BookingExtraDecorator {

    private static final double EXTRA_PRICE = 60.0;

    public ParkingExtra(BookableItem wrapped) {
        super(wrapped);
    }

    @Override
    public double getPrice() {
        return wrapped.getPrice() + EXTRA_PRICE;
    }

    @Override
    public String getDescription() {
        return wrapped.getDescription() + "  +  Parking Pass";
    }
}
