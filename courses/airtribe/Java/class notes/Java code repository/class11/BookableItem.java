package class11;

import java.util.List;

/**
 * DECORATOR PATTERN — Component.
 *
 * The common contract for the "priced thing inside a booking". Both the base
 * seat-cost item AND the optional extras (snack combo, parking) implement
 * this — that's what lets us stack them freely.
 *
 * getSeats() is here (not just on BasicBookingItem) so that BookingManager
 * can find out which physical seats a booking covers — even after it has
 * been wrapped in any number of extras — without caring how many decorators
 * are stacked on top. Still ISP-small: every method here is something every
 * BookableItem genuinely has.
 */
public interface BookableItem {
    double getPrice();
    String getDescription();
    List<Seat> getSeats();
}
