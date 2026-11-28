package class11;

/** DECORATOR PATTERN — Concrete Decorator. Adds a popcorn + drink combo. */
public class SnackComboExtra extends BookingExtraDecorator {

    private static final double EXTRA_PRICE = 350.0;

    public SnackComboExtra(BookableItem wrapped) {
        super(wrapped);
    }

    @Override
    public double getPrice() {
        return wrapped.getPrice() + EXTRA_PRICE;
    }

    @Override
    public String getDescription() {
        return wrapped.getDescription() + "  +  Snack Combo";
    }
}
