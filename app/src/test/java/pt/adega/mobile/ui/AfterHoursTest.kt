package pt.adega.mobile.ui
import org.junit.Test
import org.junit.Assert.*

class AfterHoursTest {
    @Test fun onlyLocalRoomCodes() {
        assertEquals(PARTY+"#000001",partyCode(PARTY+"#000001"))
        listOf("#12345", "#1234567", "?pin=123456", "#123456/","##123456").forEach {
            assertNull(partyCode(PARTY+it))
        }
        assertNull(partyCode("https://example.org/after/#123456"))
    }
}
