package class11;

import java.util.ArrayList;
import java.util.Collections;
import java.util.List;

/**
 * DECORATOR PATTERN — Concrete Component.
 *
 * The "base" priced item: just the seats the user picked. Decorators wrap
 * this object to layer extras on top.
 */
public class BasicBookingItem implements BookableItem {

    private final List<Seat> seats;

    public BasicBookingItem(List<Seat> seats) {
        if (seats == null || seats.isEmpty()) {
            throw new IllegalArgumentException("A booking must have at least one seat.");
        }
        // defensive copy + immutable view → callers can't mutate our seat list
        this.seats = Collections.unmodifiableList(new ArrayList<>(seats));
    }

    @Override
    public List<Seat> getSeats() {
        return seats;
    }

    @Override
    public double getPrice() {
        return seats.stream().mapToDouble(Seat::getPrice).sum();
    }

    @Override
    public String getDescription() {
        StringBuilder sb = new StringBuilder("Seats: ");
        for (int i = 0; i < seats.size(); i++) {
            if (i > 0) sb.append(", ");
            sb.append(seats.get(i).label());
        }
        return sb.toString();
    }
}
