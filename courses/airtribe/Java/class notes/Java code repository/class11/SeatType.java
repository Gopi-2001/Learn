package class11;

/**
 * Categories of seats. The seat's price is derived from this enum so that
 * we don't need a separate Seat subclass per category (KISS).
 */
public enum SeatType {

    REGULAR (200.0),
    PREMIUM (350.0),
    RECLINER(600.0);

    private final double price;

    SeatType(double price) {
        this.price = price;
    }

    public double getPrice() {
        return price;
    }
}
