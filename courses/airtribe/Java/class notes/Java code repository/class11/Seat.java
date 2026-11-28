package class11;

/**
 * A single seat in a screen, e.g. "A5 [PREMIUM]".
 *
 * One simple class — no factory, no subclass per category — because the
 * only thing that varies is the price, and that lives on SeatType.
 */
public class Seat {

    private final String   row;     // e.g. "A"
    private final int      number;  // e.g. 5
    private final SeatType type;

    public Seat(String row, int number, SeatType type) {
        this.row    = row;
        this.number = number;
        this.type   = type;
    }

    public String   getRow()    { return row; }
    public int      getNumber() { return number; }
    public SeatType getType()   { return type; }

    /** Price comes from the type, so we don't repeat it per seat. */
    public double getPrice() {
        return type.getPrice();
    }

    /** Human-readable label, e.g. "A5 [PREMIUM]". */
    public String label() {
        return row + number + " [" + type + "]";
    }

    /**
     * A seat's identity is its physical position (row + number), not its
     * type — this is what lets Show's seat inventory (see Show.reserveSeats)
     * recognise "A5" as the same seat regardless of which Seat instance is
     * passed in.
     */
    @Override
    public boolean equals(Object o) {
        if (this == o) return true;
        if (!(o instanceof Seat)) return false;
        Seat other = (Seat) o;
        return number == other.number && row.equals(other.row);
    }

    @Override
    public int hashCode() {
        return row.hashCode() * 31 + number;
    }
}
