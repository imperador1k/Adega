package pt.adega.mobile.ui

import pt.adega.mobile.domain.MobileState

internal data class ControlInfo(val title: String, val action: String)

internal fun controlInfo(state: MobileState): ControlInfo =
    when {
        state.control == null -> ControlInfo("Estado por confirmar", "Atualizar")
        state.canTrackPointer -> ControlInfo("Tens o comando", "Libertar")
        state.control.controller == null -> ControlInfo("Comando livre", "Assumir")
        else -> {
            val role =
                when (state.control.controller.role) {
                    "OWNER" -> "Proprietário"
                    "ADMIN" -> "Administrador"
                    "GUEST" -> "Convidado"
                    else -> "Outra pessoa"
                }
            ControlInfo(
                "Em uso · $role",
                if (state.copy(busy = false).canAcquire) "Recuperar" else "Atualizar",
            )
        }
    }
