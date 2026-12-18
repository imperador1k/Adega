package pt.adega.mobile.ui

import androidx.activity.compose.BackHandler
import androidx.compose.animation.animateColorAsState
import androidx.compose.foundation.*
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.selection.selectable
import androidx.compose.foundation.selection.selectableGroup
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.hapticfeedback.HapticFeedbackType
import androidx.compose.ui.platform.LocalHapticFeedback
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.unit.dp
import pt.adega.mobile.R
import pt.adega.mobile.domain.MobileState
import pt.adega.mobile.ui.theme.*

@Composable
fun AdegaScreen(model: AdegaViewModel) {
    val identity = model.state.identity
    var games by rememberSaveable { mutableStateOf(false) }
    if (games) { Box(Modifier.fillMaxSize().safeDrawingPadding().imePadding()) { AfterHours(model) { games = false } }; return }
    Box(Modifier.fillMaxSize().safeDrawingPadding().imePadding(), contentAlignment = Alignment.TopCenter) {
        if (identity == null || identity.role == "GUEST") Welcome(model) { games = true } else Dashboard(model) { games = true }
    }
}

private enum class Page(val label: String, val icon: Int) {
    HOME("Início", R.drawable.ic_house),
    REMOTE("Comando", R.drawable.ic_touchpad),
    SOCIAL("Social", R.drawable.ic_usersround),
    PROFILE("Perfil", R.drawable.ic_settings2),
}

@Composable
private fun Dashboard(model: AdegaViewModel, games: () -> Unit) {
    var page by rememberSaveable { mutableStateOf(Page.HOME) }
    val state = model.state
    BackHandler(page != Page.HOME) { page = Page.HOME }
    BoxWithConstraints(Modifier.widthIn(max = 1000.dp).fillMaxSize()) {
        val rail = maxWidth >= 720.dp || (maxHeight < 420.dp && maxWidth > 480.dp)
        val gutter = if (maxWidth < 360.dp) Design.gap else Design.gutter
        Row {
            if (rail)
                Column(
                    Modifier.width(80.dp)
                        .fillMaxHeight()
                        .verticalScroll(rememberScrollState())
                        .selectableGroup()
                        .padding(top = 8.dp)
                ) {
                    Page.entries.forEach {
                        Destination(it, page, Modifier.fillMaxWidth()) { page = it }
                    }
                }
            Column(Modifier.weight(1f)) {
                Column(Modifier.weight(1f).fillMaxWidth().padding(horizontal = gutter)) {
                    if (page == Page.REMOTE) {
                        ControlBar(state, model)
                        if (state.error) Notice(state.message, true)
                        RemoteScreen(state, model)
                    } else
                        key(page) {
                            Entrance {
                                Column(
                                    Modifier.fillMaxSize()
                                        .verticalScroll(rememberScrollState())
                                        .padding(vertical = 16.dp),
                                    verticalArrangement = Arrangement.spacedBy(Design.gap),
                                ) {
                                    Brand()
                                    ControlBar(state, model)
                                    Message(state)
                                    when (page) {
                                        Page.HOME -> {
                                            OutlinedButton(games, Modifier.fillMaxWidth().heightIn(min=52.dp)) { Text("After Hours · Jogos") }
                                            HomeScreen(state, model) { page = Page.REMOTE }
                                        }
                                        Page.SOCIAL -> HostSocialScreen(model)
                                        Page.PROFILE -> Preferences(model)
                                        else -> Unit
                                    }
                                }
                            }
                        }
                }
                if (!rail)
                    Row(
                        Modifier.fillMaxWidth()
                            .background(Espresso)
                            .selectableGroup()
                            .padding(vertical = 4.dp)
                    ) {
                        Page.entries.forEach {
                            Destination(it, page, Modifier.weight(1f)) { page = it }
                        }
                    }
            }
        }
    }
}

@Composable
private fun Destination(item: Page, page: Page, modifier: Modifier, select: () -> Unit) {
    val active = page == item
    val tint by animateColorAsState(if (active) Gold else Soft, label = "destination")
    Column(
        modifier.selectable(active, role = Role.Tab, onClick = select).padding(vertical = 6.dp),
        horizontalAlignment = Alignment.CenterHorizontally,
    ) {
        Box(
            Modifier.background(if (active) Raised else Espresso, Design.radius)
                .padding(14.dp, 4.dp)
        ) {
            Mark(item.icon, color = tint)
        }
        Text(item.label, style = AdegaType.labelSmall, color = tint)
    }
}

@Composable
internal fun ControlBar(state: MobileState, model: AdegaViewModel) {
    val own = state.canTrackPointer
    val feedback = LocalHapticFeedback.current
    var previous by remember { mutableStateOf(own) }
    LaunchedEffect(own) {
        if (model.haptics && own != previous && state.control != null)
            feedback.performHapticFeedback(HapticFeedbackType.TextHandleMove)
        previous = own
    }
    val info = controlInfo(state)
    val color by
        animateColorAsState(
            if (own) Ready else if (state.control == null) Warning else Soft,
            label = "control",
        )
    Row(
        Modifier.fillMaxWidth().background(Panel, Design.radius).padding(start = 12.dp, end = 4.dp),
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.spacedBy(8.dp),
    ) {
        Mark(if (own) R.drawable.ic_check else R.drawable.ic_touchpad, color = color, size = 18.dp)
        Text(info.title, Modifier.weight(1f), color = color, style = AdegaType.labelMedium)
        TextButton(
            onClick = {
                when {
                    own -> model.release()
                    state.canAcquire -> model.acquire()
                    else -> model.refresh()
                }
            },
            enabled = !state.busy,
        ) {
            Text(info.action)
        }
    }
}
