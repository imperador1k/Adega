package pt.adega.mobile.ui

import org.junit.Assert.*
import org.junit.Test
import pt.adega.mobile.domain.*

class ControlInfoTest {
    private fun state(role: String, occupant: String? = null, mine: Boolean = false) =
        MobileState(
            Identity(role, "Teste"),
            ControlState(occupant?.let { Controller(it, 1, 1) }, mine, 10),
        )

    @Test
    fun noAssumptionBeforeStatus() {
        assertEquals("Atualizar", controlInfo(MobileState()).action)
        assertEquals("Assumir", controlInfo(state("GUEST")).action)
    }

    @Test
    fun ownershipAndPriority() {
        assertEquals("Libertar", controlInfo(state("ADMIN", "ADMIN", true)).action)
        assertEquals("Recuperar", controlInfo(state("OWNER", "ADMIN")).action)
        assertEquals("Recuperar", controlInfo(state("ADMIN", "GUEST")).action)
        assertEquals("Atualizar", controlInfo(state("GUEST", "ADMIN")).action)
        assertEquals("Atualizar", controlInfo(state("ADMIN", "OWNER")).action)
    }

    @Test
    fun heartbeatDoesNotChangeLabelOrGrantControl() {
        val busy = state("OWNER", "GUEST").copy(busy = true)
        assertEquals("Recuperar", controlInfo(busy).action)
        assertFalse(busy.canAcquire)
        assertFalse(busy.canTrackPointer)
    }

    @Test
    fun composedTextBeforeReturn() {
        val keyboard = LiveKeyboardSync()
        val queue = RemoteInputQueue()
        assertTrue(keyboard.replace("a", queue::enqueue))
        assertTrue(keyboard.enter("á", queue::enqueue))
        assertEquals(RemoteInput.Text("a"), queue.take())
        assertEquals(RemoteInput.Key("BackSpace"), queue.take())
        assertEquals(RemoteInput.Text("á"), queue.take())
        assertEquals(RemoteInput.Key("Return"), queue.take())
        assertFalse(queue.pending)
    }
}
