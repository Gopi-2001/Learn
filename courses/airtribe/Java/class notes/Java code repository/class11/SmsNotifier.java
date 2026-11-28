package class11;

/** OBSERVER PATTERN — concrete Observer: sends an SMS to the user. */
public class SmsNotifier implements BookingObserver {

    private final String phoneNumber;

    public SmsNotifier(String phoneNumber) {
        this.phoneNumber = phoneNumber;
    }

    @Override
    public void update(Booking booking) {
        System.out.printf("    [SMS   -> %s] Booking %s is now %s%n",
                phoneNumber, booking.getBookingId(), booking.getStatus());
    }
}
