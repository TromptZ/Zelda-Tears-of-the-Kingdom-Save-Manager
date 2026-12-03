#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""TotK Save Manager - a portable GUI for TotK Recomp save profiles.

The tool never parses, converts or edits save data. It copies save trees,
hashes their bytes for integrity checks and keeps timestamped backups before
every change. Every write is refused while totk.exe is running.

Author: Trompt
"""

from __future__ import annotations

import argparse
import ctypes
import hashlib
import json
import os
import queue
import re
import shutil
import subprocess
import sys
import tempfile
import threading
from collections import deque
from datetime import datetime
from pathlib import Path

try:
    import tkinter as tk
    from tkinter import filedialog, font as tkfont, messagebox, ttk

    TK_IMPORT_ERROR = None
except Exception as exc:  # pragma: no cover - only on a Python built without Tk
    tk = None
    filedialog = None
    tkfont = None
    messagebox = None
    ttk = None
    TK_IMPORT_ERROR = exc

APP_NAME = "TotK Save Manager"
APP_VERSION = "1.0.0"
CONFIG_FORMAT = 1
STORE_FORMAT = 1
TITLE_ID = "0100F2C0115B6000"
SLOT_COUNT = 6

# Windows 11 inspired palette.
BG = "#F3F3F3"
CARD = "#FFFFFF"
BORDER = "#E3E3E3"
TEXT = "#1B1B1B"
MUTED = "#6B6B6B"
ACCENT = "#0F6CBD"
ACCENT_ACTIVE = "#0C5AA0"
ACCENT_DISABLED = "#A8C6E2"
SUCCESS = "#0F7B0F"
DANGER = "#C42B1C"
ROW_ACTIVE = "#EAF4FD"


# ---------------------------------------------------------------------------
# Language
# ---------------------------------------------------------------------------

LANGUAGES = ("en", "pt", "es")
LANGUAGE_NAMES = {"en": "English", "pt": "Português (Brasil)", "es": "Español"}
LAUNCH_MODES = ("keep", "minimize", "close")

LANGUAGE = "en"

STRINGS = {
    "en": {
        "subtitle": "Switch, back up, and import Tears of the Kingdom saves safely "
        "without modifying your files.",
        "settings": "Settings",
        "game_folder": "GAME FOLDER",
        "browse": "Browse...",
        "pill_no_folder": "No game folder selected",
        "pill_running": "Game is running — changes are blocked",
        "pill_closed": "Game is closed — ready",
        "pill_no_save": "No save folder yet — launch the game once",
        "profiles_title": "Saved profiles",
        "count_one": "{n} profile",
        "count_many": "{n} profiles",
        "refresh": "Refresh",
        "refreshed": "Profiles refreshed.",
        "col_profile": "PROFILE",
        "col_playtime": "PLAYTIME",
        "col_modified": "LAST MODIFIED",
        "col_status": "STATUS",
        "st_active": "Active",
        "st_stored": "Stored",
        "st_missing": "Missing",
        "st_active_missing": "Active (missing)",
        "btn_switch": "Switch to Selected Profile",
        "btn_launch": "Launch Game",
        "btn_create": "Create New Profile",
        "btn_import": "Import Save (Yuzu / Ryujinx / Switch)",
        "btn_restore": "Restore Backup",
        "menu_rename": "Rename Profile",
        "menu_delete": "Delete Profile",
        "ready": "Ready.",
        "selected_info": "{name} — {files} files, {size}.",
        "act_switching": "Switching profile...",
        "act_creating": "Creating profile...",
        "act_renaming": "Renaming profile...",
        "act_deleting": "Deleting profile...",
        "act_importing": "Importing save...",
        "act_restoring": "Restoring backup...",
        "act_looking": "Looking for a save...",
        "msg_created": 'Created profile "{name}".',
        "msg_switched": 'Switched to "{name}" ({count} files).',
        "msg_switched_backup": 'Switched to "{name}" ({count} files). Backup: {backup}.',
        "msg_already_active": '"{name}" is already active.',
        "msg_renamed": 'Renamed "{old}" to "{new}".',
        "msg_rename_same": '"{name}" was already the name.',
        "msg_deleted": 'Deleted "{name}". It was moved to Restore Backup, so you can '
        "bring it back at any time.",
        "msg_deleted_plain": 'Deleted "{name}".',
        "msg_imported": 'Imported "{name}" ({count} files) and made it active.',
        "msg_imported_backup": 'Imported "{name}" ({count} files) and made it active. '
        "Backup: {backup}.",
        "msg_restored": "Restored {label} ({count} files).",
        "msg_restored_backup": "Restored {label} ({count} files). Safety backup: {backup}.",
        "msg_game_launched": "Game launched. Waiting for it to start...",
        "msg_game_started": "The game is running. Changes are blocked until you close it.",
        "msg_game_closed": "Game closed. Ready.",
        "msg_loaded": 'Loaded "{name}".',
        "msg_settings_saved": "Settings saved.",
        "note_recovered_switch": "recovered the save folder from an interrupted switch",
        "note_recovered_store": 'recovered profile "{slug}" from an interrupted store',
        "dlg_switch_title": "Switch profile",
        "dlg_switch_body": 'Load "{name}" instead?\n\n'
        "Your current save is backed up first, so nothing is lost.",
        "dlg_switch_empty": "\n\nThis profile has no save yet, so the game will start a new save.",
        "dlg_create_title": "Create new profile",
        "dlg_create_label": "Name for the new profile:",
        "dlg_create_copy": "Copy the current save into this profile",
        "dlg_rename_title": "Rename profile",
        "dlg_rename_label": "New name for this profile:",
        "dlg_delete_title": "Delete profile",
        "dlg_delete_body": 'Delete "{name}"?\n\nIt is moved to Restore Backup, so you '
        "can bring it back later. The save in your game folder is not touched.",
        "dlg_delete_active": "This profile is in use right now.\n\n"
        "Switch to another profile first, then delete this one.",
        "dlg_import_title": "Import save",
        "dlg_import_pick": "Select a Yuzu / Ryujinx / Switch save folder",
        "dlg_pick_folder": "Select the TotK Recomp folder",
        "dlg_import_found": "Found a save: {files} files ({size}), {slots} save slots.\n\n"
        "What should this profile be called?",
        "dlg_import_confirm": 'Use "{name}" now?\n\n'
        "Your current save is backed up first, so nothing is lost.",
        "dlg_import_default": "Imported Save",
        "dlg_restore_title": "Restore a backup",
        "dlg_restore_pick": "Restore backup",
        "dlg_restore_hint": "Pick a backup to bring back. Your current save is backed up first.",
        "dlg_restore_confirm": 'Bring back the backup "{label}"?\n\n'
        "Your current save is backed up first, so nothing is lost.",
        "col_backup": "BACKUP",
        "col_source": "SOURCE",
        "col_size": "SIZE",
        "msg_no_backups": "There are no backups yet. They appear here after the first "
        "switch or import.",
        "btn_ok": "OK",
        "btn_cancel": "Cancel",
        "btn_save": "Save",
        "btn_restore_now": "Restore",
        "dlg_settings_title": "Settings",
        "set_language": "Language",
        "set_language_hint": "Changes apply right away.",
        "set_launch": "On game launch",
        "opt_keep": "Keep window open (locked)",
        "opt_minimize": "Minimize to taskbar",
        "opt_close": "Close Save Manager",
        "msg_close_busy": "An operation is still running. "
        "Wait for it to finish before closing.",
        "kind_tool": "Save Manager",
        "kind_port": "TotK Recomp",
        "err_folder_missing": "That folder does not exist.",
        "err_not_game_folder": "That folder does not contain totk.exe.\n\n"
        "Pick the folder where you installed the TotK Recomp port.",
        "err_game_running": "Close the game before changing saves.",
        "err_no_folder": "Choose your TotK Recomp folder first.",
        "err_no_account": "The game has not created its save folder yet.\n\n"
        "Launch the game once, close it, then try again.",
        "err_backup_check": "The backup could not be checked, so nothing was changed.",
        "err_tx_backup": "Could not back up the game's temporary save folder. "
        "Nothing was changed.",
        "err_profile_missing": "That profile's save file is missing.",
        "err_copy_check": "The copy could not be checked, so nothing was changed.",
        "err_copy_check_detail": "The copy could not be checked, so nothing was changed. "
        "({detail})",
        "err_store_active": "Could not save your current profile. Nothing was changed.",
        "err_name_required": "Give the profile a name.",
        "err_name_taken_create": 'A profile named "{name}" already exists.',
        "err_name_taken_rename": 'Another profile is already called "{name}".',
        "err_unknown_profile": "That profile no longer exists.",
        "err_no_save_found": "No Tears of the Kingdom save was found there.\n\n"
        "Try the folder that has progress.sav, option.sav and slot_00 inside, "
        "or the folder just above it.",
        "err_invalid_backup": "That backup does not contain a valid save.",
        "err_no_exe": "The game's totk.exe was not found in that folder.",
        "msg_crash_details": "Details were written to crash.log.",
        "err_delete_active": "You can't delete the profile that is in use.\n\n"
        "Switch to another profile first, then delete this one.",
    },
    "pt": {
        "subtitle": "Troque, faça backup e importe saves de Tears of the Kingdom com "
        "segurança, sem modificar seus arquivos.",
        "settings": "Configurações",
        "game_folder": "PASTA DO JOGO",
        "browse": "Procurar...",
        "pill_no_folder": "Nenhuma pasta do jogo selecionada",
        "pill_running": "Jogo em execução — alterações bloqueadas",
        "pill_closed": "Jogo fechado — pronto",
        "pill_no_save": "Ainda sem pasta de save — abra o jogo uma vez",
        "profiles_title": "Perfis salvos",
        "count_one": "{n} perfil",
        "count_many": "{n} perfis",
        "refresh": "Atualizar",
        "refreshed": "Perfis atualizados.",
        "col_profile": "PERFIL",
        "col_playtime": "TEMPO DE JOGO",
        "col_modified": "ÚLTIMA ALTERAÇÃO",
        "col_status": "STATUS",
        "st_active": "Ativo",
        "st_stored": "Guardado",
        "st_missing": "Ausente",
        "st_active_missing": "Ativo (ausente)",
        "btn_switch": "Trocar para o perfil selecionado",
        "btn_launch": "Abrir jogo",
        "btn_create": "Criar novo perfil",
        "btn_import": "Importar save (Yuzu / Ryujinx / Switch)",
        "btn_restore": "Restaurar backup",
        "menu_rename": "Renomear perfil",
        "menu_delete": "Excluir perfil",
        "ready": "Pronto.",
        "selected_info": "{name} — {files} arquivos, {size}.",
        "act_switching": "Trocando de perfil...",
        "act_creating": "Criando perfil...",
        "act_renaming": "Renomeando perfil...",
        "act_deleting": "Excluindo perfil...",
        "act_importing": "Importando save...",
        "act_restoring": "Restaurando backup...",
        "act_looking": "Procurando um save...",
        "msg_created": 'Perfil "{name}" criado.',
        "msg_switched": 'Trocado para "{name}" ({count} arquivos).',
        "msg_switched_backup": 'Trocado para "{name}" ({count} arquivos). Backup: {backup}.',
        "msg_already_active": '"{name}" já está ativo.',
        "msg_renamed": '"{old}" renomeado para "{new}".',
        "msg_rename_same": '"{name}" já era o nome.',
        "msg_deleted": 'Perfil "{name}" excluído. Ele foi movido para Restore Backup, '
        "então você pode recuperá-lo quando quiser.",
        "msg_deleted_plain": 'Perfil "{name}" excluído.',
        "msg_imported": 'Save "{name}" importado ({count} arquivos) e ativado.',
        "msg_imported_backup": 'Save "{name}" importado ({count} arquivos) e ativado. '
        "Backup: {backup}.",
        "msg_restored": "Backup {label} restaurado ({count} arquivos).",
        "msg_restored_backup": "Backup {label} restaurado ({count} arquivos). "
        "Backup de segurança: {backup}.",
        "msg_game_launched": "Jogo iniciado. Aguardando ele abrir...",
        "msg_game_started": "O jogo está rodando. As alterações ficam bloqueadas até "
        "você fechá-lo.",
        "msg_game_closed": "Jogo fechado. Pronto.",
        "msg_loaded": '"{name}" carregado.',
        "msg_settings_saved": "Configurações salvas.",
        "note_recovered_switch": "recuperei a pasta do save de uma troca interrompida",
        "note_recovered_store": 'recuperei o perfil "{slug}" de um salvamento interrompido',
        "dlg_switch_title": "Trocar de perfil",
        "dlg_switch_body": 'Carregar "{name}" no lugar do atual?\n\n'
        "Seu save atual é copiado antes, então nada se perde.",
        "dlg_switch_empty": "\n\nEste perfil ainda não tem save, então o jogo vai começar "
        "um novo save.",
        "dlg_create_title": "Criar novo perfil",
        "dlg_create_label": "Nome do novo perfil:",
        "dlg_create_copy": "Copiar o save atual para este perfil",
        "dlg_rename_title": "Renomear perfil",
        "dlg_rename_label": "Novo nome para este perfil:",
        "dlg_delete_title": "Excluir perfil",
        "dlg_delete_body": 'Excluir "{name}"?\n\nEle é movido para Restore Backup, então '
        "você pode recuperá-lo depois. O save na pasta do jogo não é tocado.",
        "dlg_delete_active": "Este perfil está em uso agora.\n\n"
        "Troque para outro perfil primeiro e depois exclua este.",
        "dlg_import_title": "Importar save",
        "dlg_import_pick": "Escolha uma pasta de save do Yuzu / Ryujinx / Switch",
        "dlg_pick_folder": "Escolha a pasta do TotK Recomp",
        "dlg_import_found": "Encontrei um save: {files} arquivos ({size}), {slots} slots de "
        "save.\n\nQual nome dar a este perfil?",
        "dlg_import_confirm": 'Usar "{name}" agora?\n\n'
        "Seu save atual é copiado antes, então nada se perde.",
        "dlg_import_default": "Save importado",
        "dlg_restore_title": "Restaurar um backup",
        "dlg_restore_pick": "Restaurar backup",
        "dlg_restore_hint": "Escolha um backup para voltar. Seu save atual é copiado antes.",
        "dlg_restore_confirm": 'Voltar o backup "{label}"?\n\n'
        "Seu save atual é copiado antes, então nada se perde.",
        "col_backup": "BACKUP",
        "col_source": "ORIGEM",
        "col_size": "TAMANHO",
        "msg_no_backups": "Ainda não há backups. Eles aparecem aqui depois da primeira "
        "troca ou importação.",
        "btn_ok": "OK",
        "btn_cancel": "Cancelar",
        "btn_save": "Salvar",
        "btn_restore_now": "Restaurar",
        "dlg_settings_title": "Configurações",
        "set_language": "Idioma",
        "set_language_hint": "As mudanças valem na hora.",
        "set_launch": "Ao iniciar o jogo",
        "opt_keep": "Manter a janela aberta (bloqueada)",
        "opt_minimize": "Minimizar para a barra de tarefas",
        "opt_close": "Fechar o Save Manager",
        "msg_close_busy": "Uma operação ainda está em andamento. "
        "Espere terminar antes de fechar.",
        "kind_tool": "Save Manager",
        "kind_port": "TotK Recomp",
        "err_folder_missing": "Essa pasta não existe.",
        "err_not_game_folder": "Essa pasta não tem o totk.exe.\n\n"
        "Escolha a pasta onde você instalou o TotK Recomp.",
        "err_game_running": "Feche o jogo antes de alterar os saves.",
        "err_no_folder": "Escolha a pasta do TotK Recomp primeiro.",
        "err_no_account": "O jogo ainda não criou a pasta de save.\n\n"
        "Abra o jogo uma vez, feche e tente de novo.",
        "err_backup_check": "Não foi possível conferir o backup, então nada foi alterado.",
        "err_tx_backup": "Não foi possível copiar a pasta temporária do jogo. "
        "Nada foi alterado.",
        "err_profile_missing": "O save desse perfil está faltando.",
        "err_copy_check": "Não foi possível conferir a cópia, então nada foi alterado.",
        "err_copy_check_detail": "Não foi possível conferir a cópia, então nada foi "
        "alterado. ({detail})",
        "err_store_active": "Não foi possível salvar o perfil atual. Nada foi alterado.",
        "err_name_required": "Dê um nome ao perfil.",
        "err_name_taken_create": 'Já existe um perfil chamado "{name}".',
        "err_name_taken_rename": 'Outro perfil já se chama "{name}".',
        "err_unknown_profile": "Esse perfil não existe mais.",
        "err_no_save_found": "Não encontrei um save de Tears of the Kingdom ali.\n\n"
        "Tente a pasta que tem progress.sav, option.sav e slot_00 dentro, "
        "ou a pasta logo acima.",
        "err_invalid_backup": "Esse backup não contém um save válido.",
        "err_no_exe": "O totk.exe do jogo não foi encontrado nessa pasta.",
        "msg_crash_details": "Os detalhes foram gravados em crash.log.",
        "err_delete_active": "Você não pode excluir o perfil que está em uso.\n\n"
        "Troque para outro perfil primeiro e depois exclua este.",
    },
    "es": {
        "subtitle": "Cambia, haz copias de seguridad e importa partidas de Tears of the "
        "Kingdom sin modificar tus archivos.",
        "settings": "Configuración",
        "game_folder": "CARPETA DEL JUEGO",
        "browse": "Examinar...",
        "pill_no_folder": "Ninguna carpeta del juego seleccionada",
        "pill_running": "Juego en ejecución — cambios bloqueados",
        "pill_closed": "Juego cerrado — listo",
        "pill_no_save": "Aún no hay carpeta de partida — abre el juego una vez",
        "profiles_title": "Perfiles guardados",
        "count_one": "{n} perfil",
        "count_many": "{n} perfiles",
        "refresh": "Actualizar",
        "refreshed": "Perfiles actualizados.",
        "col_profile": "PERFIL",
        "col_playtime": "TIEMPO DE JUEGO",
        "col_modified": "ÚLTIMA MODIFICACIÓN",
        "col_status": "ESTADO",
        "st_active": "Activo",
        "st_stored": "Guardado",
        "st_missing": "Falta",
        "st_active_missing": "Activo (falta)",
        "btn_switch": "Cambiar al perfil seleccionado",
        "btn_launch": "Abrir juego",
        "btn_create": "Crear perfil nuevo",
        "btn_import": "Importar partida (Yuzu / Ryujinx / Switch)",
        "btn_restore": "Restaurar copia",
        "menu_rename": "Renombrar perfil",
        "menu_delete": "Eliminar perfil",
        "ready": "Listo.",
        "selected_info": "{name} — {files} archivos, {size}.",
        "act_switching": "Cambiando de perfil...",
        "act_creating": "Creando perfil...",
        "act_renaming": "Renombrando perfil...",
        "act_deleting": "Eliminando perfil...",
        "act_importing": "Importando partida...",
        "act_restoring": "Restaurando copia...",
        "act_looking": "Buscando una partida...",
        "msg_created": 'Perfil "{name}" creado.',
        "msg_switched": 'Cambiado a "{name}" ({count} archivos).',
        "msg_switched_backup": 'Cambiado a "{name}" ({count} archivos). Copia: {backup}.',
        "msg_already_active": '"{name}" ya está activo.',
        "msg_renamed": '"{old}" renombrado a "{new}".',
        "msg_rename_same": '"{name}" ya era el nombre.',
        "msg_deleted": 'Perfil "{name}" eliminado. Se movió a Restore Backup, así que '
        "puedes recuperarlo cuando quieras.",
        "msg_deleted_plain": 'Perfil "{name}" eliminado.',
        "msg_imported": 'Partida "{name}" importada ({count} archivos) y activada.',
        "msg_imported_backup": 'Partida "{name}" importada ({count} archivos) y activada. '
        "Copia: {backup}.",
        "msg_restored": "Copia {label} restaurada ({count} archivos).",
        "msg_restored_backup": "Copia {label} restaurada ({count} archivos). "
        "Copia de seguridad: {backup}.",
        "msg_game_launched": "Juego iniciado. Esperando a que abra...",
        "msg_game_started": "El juego está en ejecución. Los cambios están bloqueados "
        "hasta que lo cierres.",
        "msg_game_closed": "Juego cerrado. Listo.",
        "msg_loaded": '"{name}" cargado.',
        "msg_settings_saved": "Configuración guardada.",
        "note_recovered_switch": "recuperé la carpeta de la partida de un cambio interrumpido",
        "note_recovered_store": 'recuperé el perfil "{slug}" de un guardado interrumpido',
        "dlg_switch_title": "Cambiar de perfil",
        "dlg_switch_body": '¿Cargar "{name}" en su lugar?\n\n'
        "Tu partida actual se copia antes, así que no se pierde nada.",
        "dlg_switch_empty": "\n\nEste perfil aún no tiene partida, así que el juego "
        "empezará una nueva.",
        "dlg_create_title": "Crear perfil nuevo",
        "dlg_create_label": "Nombre del perfil nuevo:",
        "dlg_create_copy": "Copiar la partida actual a este perfil",
        "dlg_rename_title": "Renombrar perfil",
        "dlg_rename_label": "Nuevo nombre para este perfil:",
        "dlg_delete_title": "Eliminar perfil",
        "dlg_delete_body": '¿Eliminar "{name}"?\n\nSe mueve a Restore Backup, así que '
        "puedes recuperarlo después. La partida en tu carpeta del juego no se toca.",
        "dlg_delete_active": "Este perfil está en uso ahora.\n\n"
        "Cambia a otro perfil primero y luego elimina este.",
        "dlg_import_title": "Importar partida",
        "dlg_import_pick": "Elige una carpeta de partida de Yuzu / Ryujinx / Switch",
        "dlg_pick_folder": "Elige la carpeta del TotK Recomp",
        "dlg_import_found": "Encontré una partida: {files} archivos ({size}), {slots} "
        "ranuras.\n\n¿Cómo quieres llamar a este perfil?",
        "dlg_import_confirm": '¿Usar "{name}" ahora?\n\n'
        "Tu partida actual se copia antes, así que no se pierde nada.",
        "dlg_import_default": "Partida importada",
        "dlg_restore_title": "Restaurar una copia",
        "dlg_restore_pick": "Restaurar copia",
        "dlg_restore_hint": "Elige una copia para volver. Tu partida actual se copia antes.",
        "dlg_restore_confirm": '¿Volver la copia "{label}"?\n\n'
        "Tu partida actual se copia antes, así que no se pierde nada.",
        "col_backup": "COPIA",
        "col_source": "ORIGEN",
        "col_size": "TAMAÑO",
        "msg_no_backups": "Aún no hay copias. Aparecen aquí después del primer cambio "
        "o importación.",
        "btn_ok": "OK",
        "btn_cancel": "Cancelar",
        "btn_save": "Guardar",
        "btn_restore_now": "Restaurar",
        "dlg_settings_title": "Configuración",
        "set_language": "Idioma",
        "set_language_hint": "Los cambios se aplican al instante.",
        "set_launch": "Al iniciar el juego",
        "opt_keep": "Mantener la ventana abierta (bloqueada)",
        "opt_minimize": "Minimizar a la barra de tareas",
        "opt_close": "Cerrar Save Manager",
        "msg_close_busy": "Todavía hay una operación en curso. "
        "Espera a que termine antes de cerrar.",
        "kind_tool": "Save Manager",
        "kind_port": "TotK Recomp",
        "err_folder_missing": "Esa carpeta no existe.",
        "err_not_game_folder": "Esa carpeta no tiene totk.exe.\n\n"
        "Elige la carpeta donde instalaste el TotK Recomp.",
        "err_game_running": "Cierra el juego antes de cambiar las partidas.",
        "err_no_folder": "Elige la carpeta del TotK Recomp primero.",
        "err_no_account": "El juego aún no creó su carpeta de partida.\n\n"
        "Abre el juego una vez, ciérralo y vuelve a intentarlo.",
        "err_backup_check": "No se pudo comprobar la copia, así que no se cambió nada.",
        "err_tx_backup": "No se pudo copiar la carpeta temporal del juego. "
        "No se cambió nada.",
        "err_profile_missing": "Falta la partida de ese perfil.",
        "err_copy_check": "No se pudo comprobar la copia, así que no se cambió nada.",
        "err_copy_check_detail": "No se pudo comprobar la copia, así que no se cambió "
        "nada. ({detail})",
        "err_store_active": "No se pudo guardar tu perfil actual. No se cambió nada.",
        "err_name_required": "Ponle un nombre al perfil.",
        "err_name_taken_create": 'Ya existe un perfil llamado "{name}".',
        "err_name_taken_rename": 'Otro perfil ya se llama "{name}".',
        "err_unknown_profile": "Ese perfil ya no existe.",
        "err_no_save_found": "No encontré una partida de Tears of the Kingdom ahí.\n\n"
        "Prueba la carpeta que tiene progress.sav, option.sav y slot_00 dentro, "
        "o la carpeta justo encima.",
        "err_invalid_backup": "Esa copia no contiene una partida válida.",
        "err_no_exe": "No se encontró el totk.exe del juego en esa carpeta.",
        "msg_crash_details": "Los detalles se guardaron en crash.log.",
        "err_delete_active": "No puedes eliminar el perfil que está en uso.\n\n"
        "Cambia a otro perfil primero y luego elimina este.",
    },
}


def tr(key: str, **values) -> str:
    table = STRINGS.get(LANGUAGE) or STRINGS["en"]
    text = table.get(key)
    if text is None:
        text = STRINGS["en"].get(key, key)
    return text.format(**values) if values else text


def set_language(code: str) -> None:
    global LANGUAGE
    LANGUAGE = code if code in LANGUAGES else "en"


def detect_language() -> str:
    """First run: follow the Windows display language (pt -> pt, es -> es)."""
    if os.name == "nt":
        try:
            langid = ctypes.windll.kernel32.GetUserDefaultUILanguage()
            primary = langid & 0x3FF
            if primary == 0x16:
                return "pt"
            if primary == 0x0A:
                return "es"
        except Exception:
            pass
    return "en"


# ---------------------------------------------------------------------------
# Small helpers
# ---------------------------------------------------------------------------


def app_root() -> Path:
    return Path(__file__).resolve().parent


def now() -> datetime:
    return datetime.now()


def stamp(moment: datetime | None = None) -> str:
    return (moment or now()).strftime("%Y%m%d-%H%M%S")


def iso(moment: datetime | None = None) -> str:
    return (moment or now()).isoformat(timespec="seconds")


def human_size(count: float) -> str:
    value = float(count)
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if value < 1024 or unit == "TB":
            if unit == "B":
                return f"{value:.0f} B"
            return f"{value:.1f} {unit}"
        value /= 1024.0
    return f"{value:.1f} TB"


def human_playtime(seconds: int | float | None) -> str:
    total = int(seconds or 0)
    if total <= 0:
        return "—"
    hours, rest = divmod(total, 3600)
    minutes = rest // 60
    if hours and minutes:
        return f"{hours} h {minutes} min"
    if hours:
        return f"{hours} h"
    return f"{minutes} min"


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def tree_manifest(root: Path) -> dict:
    """Return {relative path: {size, sha256}} for every file under root."""
    root = Path(root)
    result: dict[str, dict] = {}
    if not root.is_dir():
        return result
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames.sort()
        for name in sorted(filenames):
            full = Path(dirpath) / name
            rel = full.relative_to(root).as_posix()
            try:
                stat = full.stat()
            except OSError:
                continue
            result[rel] = {"size": stat.st_size, "sha256": sha256_file(full)}
    return result


def dir_stats(root: Path | None) -> tuple[int, int, float]:
    """Return (file count, total bytes, newest mtime)."""
    if not root:
        return 0, 0, 0.0
    root = Path(root)
    if not root.is_dir():
        return 0, 0, 0.0
    files = 0
    total = 0
    newest = 0.0
    for dirpath, _dirnames, filenames in os.walk(root):
        for name in filenames:
            try:
                stat = os.stat(os.path.join(dirpath, name))
            except OSError:
                continue
            files += 1
            total += stat.st_size
            newest = max(newest, stat.st_mtime)
    return files, total, newest


def copy_tree(src: Path, dst: Path) -> None:
    """Copy a directory tree, preserving empty folders and timestamps."""
    src = Path(src)
    dst = Path(dst)
    dst.mkdir(parents=True, exist_ok=True)
    for dirpath, dirnames, filenames in os.walk(src):
        dirnames.sort()
        rel = Path(dirpath).relative_to(src)
        target = dst if rel == Path(".") else dst / rel
        target.mkdir(parents=True, exist_ok=True)
        for name in sorted(filenames):
            shutil.copy2(Path(dirpath) / name, target / name)


def rmtree(path: Path) -> None:
    path = Path(path)
    if path.exists():
        shutil.rmtree(path)


def verify_tree(src: Path, dst: Path) -> tuple[bool, str]:
    left = tree_manifest(src)
    right = tree_manifest(dst)
    if left == right:
        return True, f"{len(left)} files verified"
    missing = sorted(set(left) - set(right))
    extra = sorted(set(right) - set(left))
    changed = sorted(k for k in set(left) & set(right) if left[k] != right[k])
    detail = []
    if missing:
        detail.append(f"missing: {', '.join(missing[:3])}")
    if extra:
        detail.append(f"unexpected: {', '.join(extra[:3])}")
    if changed:
        detail.append(f"changed: {', '.join(changed[:3])}")
    return False, "; ".join(detail) or "file lists differ"


def is_save_root(path: Path | None) -> bool:
    """True when the folder looks like a TotK save container."""
    if not path:
        return False
    path = Path(path)
    if not path.is_dir():
        return False
    try:
        if (path / "progress.sav").is_file():
            return True
        if (path / "option.sav").is_file() and any(
            (path / f"slot_{i:02d}").is_dir() for i in range(SLOT_COUNT)
        ):
            return True
        if any((path / f"slot_{i:02d}" / "progress.sav").is_file() for i in range(SLOT_COUNT)):
            return True
    except OSError:
        return False
    return False


def find_save_root(base: Path, max_depth: int = 6, max_dirs: int = 6000) -> Path | None:
    """Find the first TotK save folder below (or at) base."""
    base = Path(base)
    if not base.is_dir():
        return None
    if is_save_root(base):
        return base

    skip = {
        "$recycle.bin",
        "system volume information",
        "windows",
        "program files",
        "program files (x86)",
        "$windows.~bt",
        "$windows.~ws",
        "node_modules",
    }
    pending: deque[tuple[Path, int]] = deque([(base, 0)])
    seen = 0
    candidates: list[Path] = []
    while pending and seen < max_dirs:
        current, depth = pending.popleft()
        seen += 1
        try:
            children = [c for c in current.iterdir() if c.is_dir() and not c.is_symlink()]
        except OSError:
            continue
        for child in children:
            if child.name.lower() in skip:
                continue
            if is_save_root(child):
                candidates.append(child)
            elif depth < max_depth:
                pending.append((child, depth + 1))
    if not candidates:
        return None
    candidates.sort(key=lambda p: (p.name != TITLE_ID, len(p.parts)))
    return candidates[0]


class _ProcessEntry32W(ctypes.Structure):
    _fields_ = [
        ("dwSize", ctypes.c_ulong),
        ("cntUsage", ctypes.c_ulong),
        ("th32ProcessID", ctypes.c_ulong),
        ("th32DefaultHeapID", ctypes.c_void_p),
        ("th32ModuleID", ctypes.c_ulong),
        ("cntThreads", ctypes.c_ulong),
        ("th32ParentProcessID", ctypes.c_ulong),
        ("pcPriClassBase", ctypes.c_long),
        ("dwFlags", ctypes.c_ulong),
        ("szExeFile", ctypes.c_wchar * 260),
    ]


_KERNEL32 = None


def _kernel32():
    global _KERNEL32
    if _KERNEL32 is None:
        lib = ctypes.WinDLL("kernel32", use_last_error=True)
        lib.CreateToolhelp32Snapshot.restype = ctypes.c_void_p
        lib.CreateToolhelp32Snapshot.argtypes = [ctypes.c_ulong, ctypes.c_ulong]
        lib.Process32FirstW.argtypes = [ctypes.c_void_p, ctypes.POINTER(_ProcessEntry32W)]
        lib.Process32NextW.argtypes = [ctypes.c_void_p, ctypes.POINTER(_ProcessEntry32W)]
        lib.CloseHandle.argtypes = [ctypes.c_void_p]
        _KERNEL32 = lib
    return _KERNEL32


def is_game_running() -> bool:
    """True while totk.exe is alive (Windows), without spawning a process."""
    if os.name != "nt":
        return False
    try:
        kernel32 = _kernel32()
        snapshot = kernel32.CreateToolhelp32Snapshot(0x00000002, 0)  # TH32CS_SNAPPROCESS
        if not snapshot or snapshot == ctypes.c_void_p(-1).value:
            return False
        try:
            entry = _ProcessEntry32W()
            entry.dwSize = ctypes.sizeof(_ProcessEntry32W)
            if not kernel32.Process32FirstW(snapshot, ctypes.byref(entry)):
                return False
            while True:
                if entry.szExeFile.lower() == "totk.exe":
                    return True
                if not kernel32.Process32NextW(snapshot, ctypes.byref(entry)):
                    break
        finally:
            kernel32.CloseHandle(snapshot)
    except Exception:
        return False
    return False


def enable_dpi() -> None:
    if os.name != "nt":
        return
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass


def read_json(path: Path, default):
    try:
        with open(path, "r", encoding="utf-8") as handle:
            return json.load(handle)
    except Exception:
        return default


def atomic_write_json(path: Path, data) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(path.name + ".tmp")
    with open(temp, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(data, handle, indent=2, ensure_ascii=False)
        handle.write("\n")
    os.replace(temp, path)


class SaveError(Exception):
    """A user-facing failure."""


class _WorkArea(ctypes.Structure):
    _fields_ = [
        ("left", ctypes.c_long),
        ("top", ctypes.c_long),
        ("right", ctypes.c_long),
        ("bottom", ctypes.c_long),
    ]


def _in_round_rect(x: int, y: int, size: int, radius: int) -> bool:
    left, right = radius, size - radius - 1
    top, bottom = radius, size - radius - 1
    if left <= x <= right or top <= y <= bottom:
        return True
    cx = left if x < left else right
    cy = top if y < top else bottom
    return (x - cx) ** 2 + (y - cy) ** 2 <= radius ** 2


def _in_triangle(px: float, py: float, a, b, c) -> bool:
    def side(p1, p2, p3):
        return (p1[0] - p3[0]) * (p2[1] - p3[1]) - (p2[0] - p3[0]) * (p1[1] - p3[1])

    point = (px + 0.5, py + 0.5)
    d1 = side(point, a, b)
    d2 = side(point, b, c)
    d3 = side(point, c, a)
    negative = d1 < 0 or d2 < 0 or d3 < 0
    positive = d1 > 0 or d2 > 0 or d3 > 0
    return not (negative and positive)


def write_crash_log(exc) -> None:
    try:
        import traceback

        text = "".join(traceback.format_exception(type(exc), exc, exc.__traceback__))
        (app_root() / "crash.log").write_text(text, encoding="utf-8")
    except Exception:
        pass


# ---------------------------------------------------------------------------
# Core logic
# ---------------------------------------------------------------------------


class SaveManager:
    def __init__(self, tool_dir: Path, data_dir: Path | None = None):
        self.tool_dir = Path(tool_dir)
        self.config_path = self.tool_dir / "config.json"
        self.data_dir = Path(data_dir) if data_dir else self.tool_dir / "data"
        self.profiles_dir = self.data_dir / "profiles"
        self.backups_dir = self.data_dir / "backups"
        self.store_path = self.data_dir / "profiles.json"

        self.config = read_json(self.config_path, {}) or {}
        if not isinstance(self.config, dict):
            self.config = {}
        self.store = read_json(self.store_path, {}) or {}
        if not isinstance(self.store, dict):
            self.store = {}
        self.store.setdefault("format", STORE_FORMAT)
        self.store.setdefault("active", None)
        self.store.setdefault("profiles", [])
        if not isinstance(self.store.get("profiles"), list):
            self.store["profiles"] = []

        self.game_dir: Path | None = None
        self.account_id: str | None = None
        configured = str(self.config.get("game_dir") or "").strip()
        if configured:
            candidate = Path(configured)
            if candidate.is_dir():
                self.game_dir = candidate
                self.account_id = self.detect_account()

        set_language(self.language())

    # -- paths -------------------------------------------------------------

    @property
    def save_root(self) -> Path | None:
        return self.game_dir / "profile" / "save" if self.game_dir else None

    @property
    def live_dir(self) -> Path | None:
        if not self.game_dir or not self.account_id:
            return None
        return self.save_root / self.account_id

    @property
    def active_slug(self):
        return self.store.get("active")

    def store_dir(self, slug: str) -> Path:
        return self.profiles_dir / slug

    def is_valid(self) -> bool:
        return bool(self.game_dir and (self.game_dir / "totk.exe").is_file())

    # -- config / store ----------------------------------------------------

    def save_config(self) -> None:
        self.config["format"] = CONFIG_FORMAT
        atomic_write_json(self.config_path, self.config)

    def save_store(self) -> None:
        self.store["format"] = STORE_FORMAT
        atomic_write_json(self.store_path, self.store)

    # -- preferences -------------------------------------------------------

    def language(self) -> str:
        code = str(self.config.get("language") or "").lower()
        if code in LANGUAGES:
            return code
        code = detect_language()
        self.config["language"] = code
        try:
            self.save_config()
        except OSError:
            pass
        return code

    def set_language(self, code: str) -> None:
        if code not in LANGUAGES:
            return
        self.config["language"] = code
        self.save_config()

    def launch_mode(self) -> str:
        mode = str(self.config.get("on_launch") or "").lower()
        return mode if mode in LAUNCH_MODES else "keep"

    def set_launch_mode(self, mode: str) -> None:
        if mode not in LAUNCH_MODES:
            return
        self.config["on_launch"] = mode
        self.save_config()

    def set_game_dir(self, path: Path) -> None:
        target = Path(path).expanduser()
        try:
            target = target.resolve()
        except OSError:
            pass
        if not target.is_dir():
            raise SaveError(tr("err_folder_missing"))
        if not (target / "totk.exe").is_file():
            raise SaveError(tr("err_not_game_folder"))
        self.game_dir = target
        self.account_id = self.detect_account()
        self.config["game_dir"] = str(target)
        self.save_config()
        if self.account_id:
            self.store["account_id"] = self.account_id
            self.save_store()

    def detect_account(self) -> str | None:
        root = self.save_root
        if not root or not root.is_dir():
            return None
        stored = self.store.get("account_id")
        if stored and (root / stored).is_dir():
            return stored
        candidates: list[Path] = []
        try:
            for child in root.iterdir():
                if not child.is_dir() or child.name.startswith("."):
                    continue
                if is_save_root(child) or (child / "option.sav").is_file():
                    candidates.append(child)
        except OSError:
            return None
        if not candidates:
            return None
        candidates.sort(key=lambda p: dir_stats(p)[2], reverse=True)
        return candidates[0].name

    def read_playtime(self) -> int:
        if not self.game_dir:
            return 0
        path = self.game_dir / "profile" / "playtime.txt"
        try:
            text = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            return 0
        match = re.search(r"total_seconds\s+(\d+)", text)
        return int(match.group(1)) if match else 0

    # -- profile registry --------------------------------------------------

    def profile_by_slug(self, slug: str):
        for profile in self.store["profiles"]:
            if profile.get("slug") == slug:
                return profile
        return None

    def _unique_slug(self, name: str) -> str:
        base = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or "profile"
        used = {p.get("slug") for p in self.store["profiles"]}
        slug = base
        index = 2
        while slug in used:
            slug = f"{base}-{index}"
            index += 1
        return slug

    def _unique_name(self, name: str) -> str:
        existing = {str(p.get("name", "")).lower() for p in self.store["profiles"]}
        if name.lower() not in existing:
            return name
        index = 2
        while f"{name} ({index})".lower() in existing:
            index += 1
        return f"{name} ({index})"

    def _register(self, name: str, source: str, playtime: int, base: int | None = None):
        clean = (name or "").strip() or "Profile"
        entry = {
            "slug": self._unique_slug(clean),
            "name": clean,
            "created": iso(),
            "saved_at": iso(),
            "playtime_seconds": int(playtime or 0),
            # profile/playtime.txt is one counter for the whole install, so each
            # profile remembers where its own count started.
            "playtime_base": int(self.read_playtime() if base is None else base),
            "source": source,
            "empty": False,
        }
        self.store["profiles"].append(entry)
        return entry

    def _own_playtime(self, profile: dict) -> int:
        base = int(profile.get("playtime_base", 0) or 0)
        return max(0, self.read_playtime() - base)

    def active_playtime(self) -> int:
        profile = self.profile_by_slug(self.active_slug or "")
        if profile:
            return self._own_playtime(profile)
        return self.read_playtime()

    def ensure_registered(self) -> str | None:
        if not self.is_valid():
            return None
        note = None
        if not is_game_running():
            note = self.recover_pending()
        if self.account_id is None:
            self.account_id = self.store.get("account_id")
        if self.account_id:
            self.store["account_id"] = self.account_id

        slugs = [p.get("slug") for p in self.store["profiles"]]
        if not slugs:
            live = self.live_dir
            if live and live.is_dir() and any(live.iterdir()):
                entry = self._register("Main Profile", "detected", self.read_playtime(), base=0)
                self.store["active"] = entry["slug"]
        elif self.store.get("active") not in slugs:
            self.store["active"] = None
        self.save_store()
        return note

    def profile_rows(self) -> list[dict]:
        rows = []
        for profile in self.store["profiles"]:
            slug = profile.get("slug")
            is_active = slug == self.store.get("active")
            path = self.live_dir if is_active else self.store_dir(slug)
            files, size, newest = dir_stats(path)
            playtime = (
                self._own_playtime(profile) if is_active else profile.get("playtime_seconds", 0)
            )
            status = tr("st_active") if is_active else tr("st_stored")
            tag = "active" if is_active else "stored"
            if not path or not path.is_dir():
                tag = "missing"
                status = tr("st_active_missing") if is_active else tr("st_missing")
            rows.append(
                {
                    "slug": slug,
                    "name": profile.get("name") or slug,
                    "playtime": human_playtime(playtime),
                    "modified": datetime.fromtimestamp(newest).strftime("%Y-%m-%d %H:%M")
                    if newest
                    else "—",
                    "status": status,
                    "files": files,
                    "bytes": size,
                    "tag": tag,
                    "empty": bool(profile.get("empty")),
                }
            )
        rows.sort(key=lambda r: (r["tag"] != "active", r["name"].lower()))
        return rows

    def _guard_writable(self) -> None:
        if is_game_running():
            raise SaveError(tr("err_game_running"))
        if not self.is_valid():
            raise SaveError(tr("err_no_folder"))
        if not self.account_id:
            raise SaveError(tr("err_no_account"))

    # -- copying -----------------------------------------------------------

    def recover_pending(self) -> str | None:
        """Clean up after an operation that was interrupted (power loss, kill).

        The live save is only renamed away for the two renames of replace_live,
        so a leftover ".totk-saves-old-*" next to a missing live folder is the
        real save and gets restored.
        """
        notes: list[str] = []
        root = self.save_root
        if root and root.is_dir() and self.account_id:
            live = root / self.account_id
            olds = sorted(p for p in root.glob(".totk-saves-old-*") if p.is_dir())
            stages = [p for p in root.glob(".totk-saves-staging-*") if p.is_dir()]
            if not live.exists() and olds:
                newest = max(olds, key=lambda p: p.stat().st_mtime)
                newest.rename(live)
                olds.remove(newest)
                notes.append(tr("note_recovered_switch"))
            for leftover in olds + stages:
                rmtree(leftover)

        if self.profiles_dir.is_dir():
            for staging in self.profiles_dir.glob(".*.staging"):
                rmtree(staging)
            for previous in self.profiles_dir.glob(".*.old"):
                slug = previous.name[1:-4]
                store = self.profiles_dir / slug
                if slug and not store.exists():
                    previous.rename(store)
                    notes.append(tr("note_recovered_store", slug=slug))
                else:
                    rmtree(previous)

        return "; ".join(notes) if notes else None

    def _new_backup_dir(self, label: str) -> Path:
        base = f"{stamp()}-{label}"
        candidate = self.backups_dir / base
        index = 2
        while candidate.exists():
            candidate = self.backups_dir / f"{base}-{index}"
            index += 1
        return candidate

    def make_backup(self, label: str) -> Path | None:
        live = self.live_dir
        if not live or not live.is_dir() or not any(live.iterdir()):
            return None
        destination = self._new_backup_dir(label)
        payload = destination / "save"
        source_manifest = tree_manifest(live)
        try:
            copy_tree(live, payload)
            if tree_manifest(payload) != source_manifest:
                raise SaveError(tr("err_backup_check"))
            atomic_write_json(
                destination / "manifest.json",
                {
                    "format": 1,
                    "created": iso(),
                    "label": label,
                    "account_id": self.account_id,
                    "playtime_seconds": self.active_playtime(),
                    "install_playtime_seconds": self.read_playtime(),
                    "files": source_manifest,
                },
            )
        except Exception:
            rmtree(destination)
            raise
        return destination

    def quarantine_save_tx(self) -> Path | None:
        if not self.game_dir:
            return None
        transaction = self.game_dir / "profile" / "save-tx"
        if not transaction.is_dir():
            return None
        try:
            has_content = any(transaction.iterdir())
        except OSError:
            has_content = False
        if not has_content:
            rmtree(transaction)
            return None
        destination = self._new_backup_dir("save-tx")
        try:
            copy_tree(transaction, destination / "save-tx")
            if tree_manifest(transaction) != tree_manifest(destination / "save-tx"):
                raise SaveError(tr("err_tx_backup"))
        except Exception:
            rmtree(destination)
            raise
        rmtree(transaction)
        return destination

    def replace_live(self, source: Path) -> int:
        if not self.account_id:
            raise SaveError(tr("err_no_account"))
        source = Path(source)
        if not source.is_dir():
            raise SaveError(tr("err_profile_missing"))
        parent = self.save_root
        parent.mkdir(parents=True, exist_ok=True)
        live = parent / self.account_id
        tag = stamp()
        staging = parent / f".totk-saves-staging-{tag}"
        old = parent / f".totk-saves-old-{tag}"
        rmtree(staging)
        rmtree(old)

        source_manifest = tree_manifest(source)
        copy_tree(source, staging)
        if tree_manifest(staging) != source_manifest:
            rmtree(staging)
            raise SaveError(tr("err_copy_check"))

        had_live = live.exists()
        if had_live:
            live.rename(old)
        try:
            staging.rename(live)
        except Exception:
            if had_live and old.exists() and not live.exists():
                old.rename(live)
            rmtree(staging)
            raise
        rmtree(old)
        return len(source_manifest)

    def _store_active(self) -> None:
        slug = self.active_slug
        live = self.live_dir
        if not slug or not live or not live.is_dir():
            return
        store = self.store_dir(slug)
        staging = self.profiles_dir / f".{slug}.staging"
        rmtree(staging)
        self.profiles_dir.mkdir(parents=True, exist_ok=True)
        source_manifest = tree_manifest(live)
        copy_tree(live, staging)
        if tree_manifest(staging) != source_manifest:
            rmtree(staging)
            raise SaveError(tr("err_store_active"))
        previous = self.profiles_dir / f".{slug}.old"
        rmtree(previous)
        if store.exists():
            store.rename(previous)
        try:
            staging.rename(store)
        except Exception:
            if previous.exists() and not store.exists():
                previous.rename(store)
            rmtree(staging)
            raise
        rmtree(previous)
        profile = self.profile_by_slug(slug)
        if profile:
            profile["saved_at"] = iso()
            profile["playtime_seconds"] = self._own_playtime(profile)
            profile["empty"] = not source_manifest
        self.save_store()

    # -- operations --------------------------------------------------------

    def create_profile(self, name: str, copy_current: bool) -> str:
        self._guard_writable()
        clean = (name or "").strip()
        if not clean:
            raise SaveError(tr("err_name_required"))
        if any(p.get("name", "").lower() == clean.lower() for p in self.store["profiles"]):
            raise SaveError(tr("err_name_taken_create", name=clean))

        install = self.read_playtime()
        inherited = self.active_playtime() if copy_current else 0
        entry = self._register(
            clean, "local", inherited, base=max(0, install - inherited)
        )
        store = self.store_dir(entry["slug"])
        store.mkdir(parents=True, exist_ok=True)
        if copy_current and self.live_dir and self.live_dir.is_dir():
            copy_tree(self.live_dir, store)
            ok, detail = verify_tree(self.live_dir, store)
            if not ok:
                rmtree(store)
                raise SaveError(tr("err_copy_check_detail", detail=detail))
            entry["empty"] = False
        else:
            entry["empty"] = True
        self.save_store()
        return tr("msg_created", name=clean)

    def rename_profile(self, slug: str, name: str) -> str:
        self._guard_writable()
        profile = self.profile_by_slug(slug)
        if not profile:
            raise SaveError(tr("err_unknown_profile"))
        clean = (name or "").strip()
        if not clean:
            raise SaveError(tr("err_name_required"))
        for other in self.store["profiles"]:
            if other is not profile and str(other.get("name", "")).lower() == clean.lower():
                raise SaveError(tr("err_name_taken_rename", name=clean))
        old = profile.get("name") or slug
        if old == clean:
            return tr("msg_rename_same", name=clean)
        profile["name"] = clean
        self.save_store()
        return tr("msg_renamed", old=old, new=clean)

    def delete_profile(self, slug: str) -> str:
        self._guard_writable()
        profile = self.profile_by_slug(slug)
        if not profile:
            raise SaveError(tr("err_unknown_profile"))
        if slug == self.active_slug:
            raise SaveError(tr("err_delete_active"))

        name = profile.get("name") or slug
        store = self.store_dir(slug)
        kept: Path | None = None
        if store.is_dir():
            destination = self._new_backup_dir(f"deleted-{slug}")
            try:
                destination.mkdir(parents=True, exist_ok=True)
                files = tree_manifest(store)
                store.rename(destination / "save")
                atomic_write_json(
                    destination / "manifest.json",
                    {
                        "format": 1,
                        "created": iso(),
                        "label": f"deleted-{slug}",
                        "account_id": self.account_id,
                        "playtime_seconds": int(profile.get("playtime_seconds", 0) or 0),
                        "install_playtime_seconds": self.read_playtime(),
                        "files": files,
                    },
                )
            except Exception:
                if (destination / "save").is_dir() and not store.exists():
                    (destination / "save").rename(store)
                rmtree(destination)
                raise
            kept = destination

        self.store["profiles"] = [
            p for p in self.store["profiles"] if p.get("slug") != slug
        ]
        self.save_store()
        if kept:
            return tr("msg_deleted", name=name)
        return tr("msg_deleted_plain", name=name)

    def switch_to(self, slug: str) -> str:
        self._guard_writable()
        profile = self.profile_by_slug(slug)
        if not profile:
            raise SaveError(tr("err_unknown_profile"))
        if slug == self.active_slug:
            return tr("msg_already_active", name=profile["name"])
        store = self.store_dir(slug)
        if not store.is_dir():
            raise SaveError(tr("err_profile_missing"))

        backup = self.make_backup("before-switch")
        self._store_active()
        self.quarantine_save_tx()
        count = self.replace_live(store)
        self.store["active"] = slug
        profile["saved_at"] = iso()
        # Resume this profile's own count where it was left off.
        profile["playtime_base"] = max(
            0, self.read_playtime() - int(profile.get("playtime_seconds", 0) or 0)
        )
        self.save_store()
        suffix = f" Backup: {backup.name}." if backup else ""
        return tr(
            "msg_switched_backup" if backup else "msg_switched",
            name=profile["name"],
            count=count,
            backup=backup.name if backup else "",
        )

    def import_save(self, source: Path, name: str) -> str:
        self._guard_writable()
        root = Path(source)
        if not is_save_root(root):
            found = find_save_root(root)
            if not found:
                raise SaveError(tr("err_no_save_found"))
            root = found

        clean = self._unique_name((name or "").strip() or "Imported Save")

        backup = self.make_backup("before-import")
        self._store_active()
        self.quarantine_save_tx()
        count = self.replace_live(root)

        entry = self._register(clean, "import", 0, base=self.read_playtime())
        self.store["active"] = entry["slug"]
        self.save_store()
        self._store_active()
        suffix = f" Backup: {backup.name}." if backup else ""
        return tr("msg_imported_backup" if backup else "msg_imported", name=clean, count=count, backup=backup.name if backup else "")

    def restore_backup(self, path: Path) -> str:
        self._guard_writable()
        root = Path(path)
        if (root / "save").is_dir() and is_save_root(root / "save"):
            root = root / "save"
        if not is_save_root(root):
            raise SaveError(tr("err_invalid_backup"))

        backup = self.make_backup("before-restore")
        self._store_active()
        self.quarantine_save_tx()
        count = self.replace_live(root)
        self._store_active()
        label = Path(path).name
        if label == "save":
            label = Path(path).parent.name
        suffix = f" Safety backup: {backup.name}." if backup else ""
        return tr("msg_restored_backup" if backup else "msg_restored", label=label, count=count, backup=backup.name if backup else "")

    def list_backups(self) -> list[dict]:
        items: list[dict] = []
        if self.backups_dir.is_dir():
            for folder in self.backups_dir.iterdir():
                payload = folder / "save"
                if not (folder.is_dir() and payload.is_dir()):
                    continue
                manifest = read_json(folder / "manifest.json", None)
                if not isinstance(manifest, dict):
                    # No manifest means the copy never finished; skip it.
                    continue
                files, size, newest = dir_stats(payload)
                expected = manifest.get("files")
                if isinstance(expected, dict) and len(expected) != files:
                    continue
                items.append(
                    {
                        "path": payload,
                        "label": folder.name,
                        "kind": tr("kind_tool"),
                        "when": newest,
                        "size": size,
                        "files": files,
                    }
                )
        if self.game_dir:
            folder = self.game_dir / "profile" / "save-backup"
            if folder.is_dir():
                for child in folder.iterdir():
                    if child.is_dir() and is_save_root(child):
                        files, size, newest = dir_stats(child)
                        items.append(
                            {
                                "path": child,
                                "label": child.name,
                                "kind": tr("kind_port"),
                                "when": newest,
                                "size": size,
                                "files": files,
                            }
                        )
        items.sort(key=lambda item: item["when"], reverse=True)
        return items

    def summarize(self, path: Path) -> dict:
        files, size, _newest = dir_stats(path)
        slots = sum(1 for i in range(SLOT_COUNT) if (Path(path) / f"slot_{i:02d}").is_dir())
        return {
            "files": files,
            "bytes": size,
            "size": human_size(size),
            "slots": slots,
            "has_option": (Path(path) / "option.sav").is_file(),
        }

    def launch_game(self) -> None:
        if not self.game_dir:
            raise SaveError(tr("err_no_folder"))
        executable = self.game_dir / "totk.exe"
        if not executable.is_file():
            raise SaveError(tr("err_no_exe"))
        subprocess.Popen([str(executable)], cwd=str(self.game_dir), close_fds=True)


# ---------------------------------------------------------------------------
# GUI
# ---------------------------------------------------------------------------

_TkBase = tk.Tk if TK_IMPORT_ERROR is None else object


class App(_TkBase):
    def __init__(self, tool_dir: Path, data_dir: Path | None = None, game_dir: Path | None = None):
        if TK_IMPORT_ERROR is not None:
            raise RuntimeError(f"tkinter is not available: {TK_IMPORT_ERROR}")
        super().__init__()

        self.manager = SaveManager(tool_dir, data_dir)
        self.busy = False
        self.game_running = is_game_running()
        self._results: queue.Queue = queue.Queue()
        self.recovery_note: str | None = None

        if game_dir:
            try:
                self.manager.set_game_dir(Path(game_dir))
                self.recovery_note = self.manager.ensure_registered()
            except SaveError:
                pass
        elif self.manager.is_valid():
            self.recovery_note = self.manager.ensure_registered()

        self.var_path = tk.StringVar(
            value=str(self.manager.game_dir) if self.manager.game_dir else ""
        )
        self.status_kind = "info"

        self.title(f"{APP_NAME}  ·  TotK Recomp")
        self.minsize(860, 540)
        self.configure(bg=BG)
        self.option_add("*tearOff", False)
        self.option_add("*TCombobox*Listbox.background", CARD)
        self.option_add("*TCombobox*Listbox.foreground", TEXT)
        self.option_add("*TCombobox*Listbox.selectBackground", "#E5F1FB")
        self.option_add("*TCombobox*Listbox.selectForeground", TEXT)

        self.font_family = self._pick_font()
        self._init_style()
        self._build()
        self._make_icon()
        self._place_window()
        self.refresh_all()
        if self.recovery_note:
            self.set_status(self.recovery_note.capitalize() + ".", "ok")
        else:
            self.set_status(tr("ready"), "info")
        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self.after(600, self._poll)
        self.after(40, self._drain_results)

    # -- look --------------------------------------------------------------

    def _pick_font(self) -> str:
        try:
            families = set(tkfont.families(self))
        except Exception:
            return "Segoe UI"
        for name in ("Segoe UI Variable Text", "Segoe UI", "Tahoma"):
            if name in families:
                return name
        return "TkDefaultFont"

    def _place_window(self) -> None:
        width, height = 980, 660
        if os.name == "nt":
            try:
                rect = _WorkArea()
                if ctypes.windll.user32.SystemParametersInfoW(0x0030, 0, ctypes.byref(rect), 0):
                    work_w = rect.right - rect.left
                    work_h = rect.bottom - rect.top
                    width = min(width, work_w - 40)
                    height = min(height, work_h - 80)
                    x = rect.left + (work_w - width) // 2
                    y = rect.top + (work_h - height) // 2
                    self.geometry(f"{width}x{height}+{max(x, 0)}+{max(y, 0)}")
                    return
            except Exception:
                pass
        self.geometry(f"{width}x{height}")

    def _make_icon(self) -> None:
        """Draw a small Triforce icon in code, so no asset files are needed."""
        try:
            size = 64
            image = tk.PhotoImage(width=size, height=size)
            image.put(BG, to=(0, 0, size, size))
            radius = 14
            for y in range(size):
                for x in range(size):
                    if _in_round_rect(x, y, size, radius):
                        image.put(ACCENT, (x, y))
            for points in (
                ((32, 7), (19, 30), (45, 30)),
                ((19, 30), (6, 53), (32, 53)),
                ((45, 30), (32, 53), (58, 53)),
            ):
                for y in range(size):
                    for x in range(size):
                        if _in_triangle(x, y, *points):
                            image.put("#FFFFFF", (x, y))
            self.iconphoto(True, image)
            self._icon = image
        except Exception:
            pass

    def _init_style(self) -> None:
        style = ttk.Style(self)
        try:
            style.theme_use("clam")
        except Exception:
            pass
        font = self.font_family

        style.configure(".", background=BG, foreground=TEXT, font=(font, 10))
        style.configure("App.TFrame", background=BG)
        style.configure("Card.TFrame", background=CARD)
        style.configure("TLabel", background=BG, foreground=TEXT, font=(font, 10))
        style.configure("Card.TLabel", background=CARD, foreground=TEXT, font=(font, 10))
        style.configure("Muted.TLabel", background=CARD, foreground=MUTED, font=(font, 9))
        style.configure("Title.TLabel", background=BG, foreground=TEXT, font=(font, 19, "bold"))
        style.configure("Subtitle.TLabel", background=BG, foreground=MUTED, font=(font, 10))
        style.configure("Section.TLabel", background=CARD, foreground=TEXT, font=(font, 11, "bold"))
        style.configure("Status.TLabel", background=BG, foreground=MUTED, font=(font, 9))

        style.configure(
            "Path.TEntry",
            fieldbackground="#FAFAFA",
            foreground=TEXT,
            bordercolor=BORDER,
            lightcolor=BORDER,
            darkcolor=BORDER,
            insertcolor=TEXT,
            padding=(8, 7),
        )
        style.map(
            "Path.TEntry",
            bordercolor=[("focus", ACCENT)],
            lightcolor=[("focus", ACCENT)],
            darkcolor=[("focus", ACCENT)],
        )

        style.configure(
            "Accent.TButton",
            background=ACCENT,
            foreground="#FFFFFF",
            bordercolor=ACCENT,
            focuscolor=ACCENT,
            relief="flat",
            padding=(18, 10),
            font=(font, 10, "bold"),
        )
        style.map(
            "Accent.TButton",
            background=[
                ("disabled", ACCENT_DISABLED),
                ("pressed", ACCENT_ACTIVE),
                ("active", ACCENT_ACTIVE),
            ],
            foreground=[("disabled", "#F4F4F4")],
            bordercolor=[("disabled", ACCENT_DISABLED)],
        )
        style.configure(
            "Secondary.TButton",
            background="#FBFBFB",
            foreground=TEXT,
            bordercolor="#D9D9D9",
            lightcolor="#FBFBFB",
            darkcolor="#FBFBFB",
            focuscolor="#D9D9D9",
            relief="solid",
            borderwidth=1,
            padding=(16, 9),
            font=(font, 10),
        )
        style.map(
            "Secondary.TButton",
            background=[("disabled", "#F7F7F7"), ("pressed", "#EDEDED"), ("active", "#F2F2F2")],
            foreground=[("disabled", "#A0A0A0")],
            bordercolor=[("disabled", "#ECECEC")],
        )
        style.configure(
            "Ghost.TButton",
            background=CARD,
            foreground=ACCENT,
            bordercolor=CARD,
            focuscolor=CARD,
            relief="flat",
            padding=(8, 4),
            font=(font, 9),
        )
        style.map(
            "Ghost.TButton",
            background=[("active", "#EEF4FB"), ("pressed", "#E2EDF9")],
            foreground=[("disabled", "#A0A0A0")],
        )
        style.configure(
            "Settings.TButton",
            background=BG,
            foreground=MUTED,
            bordercolor=BG,
            focuscolor=BG,
            relief="flat",
            padding=(10, 5),
            font=(font, 9),
        )
        style.map(
            "Settings.TButton",
            background=[("active", "#E8E8E8"), ("pressed", "#DEDEDE")],
            foreground=[("active", TEXT)],
        )
        style.configure(
            "Launch.TButton",
            background=SUCCESS,
            foreground="#FFFFFF",
            bordercolor=SUCCESS,
            focuscolor=SUCCESS,
            relief="flat",
            padding=(16, 9),
            font=(font, 10, "bold"),
        )
        style.map(
            "Launch.TButton",
            background=[
                ("disabled", "#9CC79C"),
                ("pressed", "#0B640B"),
                ("active", "#0B640B"),
            ],
            foreground=[("disabled", "#F4F4F4")],
            bordercolor=[("disabled", "#9CC79C")],
        )
        style.configure(
            "Card.TCheckbutton",
            background=CARD,
            foreground=TEXT,
            font=(font, 10),
            focuscolor=CARD,
        )
        style.map("Card.TCheckbutton", background=[("active", CARD)])

        style.configure(
            "Card.TRadiobutton",
            background=CARD,
            foreground=TEXT,
            font=(font, 10),
            focuscolor=CARD,
        )
        style.map("Card.TRadiobutton", background=[("active", CARD)])

        style.configure(
            "Card.TCombobox",
            fieldbackground="#FFFFFF",
            background="#FFFFFF",
            foreground=TEXT,
            arrowcolor=MUTED,
            bordercolor=BORDER,
            lightcolor=BORDER,
            darkcolor=BORDER,
            padding=(8, 6),
            font=(font, 10),
        )
        style.map(
            "Card.TCombobox",
            fieldbackground=[("readonly", "#FFFFFF")],
            foreground=[("readonly", TEXT)],
            selectbackground=[("readonly", "#FFFFFF")],
            selectforeground=[("readonly", TEXT)],
            bordercolor=[("focus", ACCENT)],
            lightcolor=[("focus", ACCENT)],
            darkcolor=[("focus", ACCENT)],
        )

        style.configure(
            "Profiles.Treeview",
            background=CARD,
            fieldbackground=CARD,
            foreground=TEXT,
            rowheight=34,
            borderwidth=0,
            relief="flat",
            font=(font, 10),
        )
        style.configure(
            "Profiles.Treeview.Heading",
            background="#FBFBFB",
            foreground=MUTED,
            relief="flat",
            borderwidth=0,
            padding=(10, 9),
            font=(font, 8, "bold"),
        )
        style.map(
            "Profiles.Treeview.Heading",
            background=[("active", "#F3F3F3")],
            foreground=[("active", MUTED)],
        )
        style.map(
            "Profiles.Treeview",
            background=[("selected", "#E5F1FB")],
            foreground=[("selected", TEXT)],
        )
        style.configure(
            "Vertical.TScrollbar",
            background="#DADADA",
            troughcolor=CARD,
            bordercolor=CARD,
            arrowcolor=MUTED,
            relief="flat",
            width=10,
        )
        style.configure("TSeparator", background=BORDER)

    # -- layout ------------------------------------------------------------

    def _build(self) -> None:
        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)

        outer = ttk.Frame(self, style="App.TFrame", padding=(24, 16, 24, 12))
        outer.grid(row=0, column=0, sticky="nsew")
        outer.columnconfigure(0, weight=1)
        outer.rowconfigure(3, weight=1)

        head = ttk.Frame(outer, style="App.TFrame")
        head.grid(row=0, column=0, sticky="ew")
        head.columnconfigure(0, weight=1)
        ttk.Label(head, text=APP_NAME, style="Title.TLabel").grid(row=0, column=0, sticky="w")
        self.btn_settings = ttk.Button(
            head,
            text=f"⚙ {tr('settings')}",
            style="Settings.TButton",
            command=self.action_settings,
        )
        self.btn_settings.grid(row=0, column=1, rowspan=2, sticky="ne", padx=(12, 0))
        self.subtitle_label = ttk.Label(
            head, text=tr("subtitle"), style="Subtitle.TLabel"
        )
        self.subtitle_label.grid(row=1, column=0, sticky="w", pady=(2, 0))

        self._build_path_card(outer, 1)
        self._build_profiles_card(outer, 3)
        self._build_actions_card(outer, 4)
        self._build_status_bar(outer, 5)

    def _build_path_card(self, parent, row: int) -> None:
        card = tk.Frame(parent, bg=CARD, highlightbackground=BORDER, highlightthickness=1)
        card.grid(row=row, column=0, sticky="ew", pady=(16, 0))
        inner = ttk.Frame(card, style="Card.TFrame", padding=(16, 12, 16, 12))
        inner.pack(fill="both", expand=True)
        inner.columnconfigure(0, weight=1)

        ttk.Label(inner, text=tr("game_folder"), style="Muted.TLabel").grid(
            row=0, column=0, columnspan=2, sticky="w"
        )
        self.entry_path = ttk.Entry(inner, textvariable=self.var_path, style="Path.TEntry")
        self.entry_path.grid(row=1, column=0, sticky="ew", pady=(6, 0), padx=(0, 8))
        self.entry_path.bind("<Return>", lambda _event: self.apply_path_from_entry())
        self.btn_browse = ttk.Button(
            inner, text=tr("browse"), style="Secondary.TButton", command=self.action_browse
        )
        self.btn_browse.grid(row=1, column=1, sticky="e", pady=(6, 0))

        pill = ttk.Frame(inner, style="Card.TFrame")
        pill.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(10, 0))
        self.pill_dot = tk.Canvas(pill, width=10, height=10, bg=CARD, highlightthickness=0)
        self.pill_dot.pack(side="left")
        self.pill_id = self.pill_dot.create_oval(1, 1, 9, 9, fill=MUTED, outline="")
        self.pill_label = ttk.Label(pill, text=tr("pill_no_folder"), style="Muted.TLabel")
        self.pill_label.pack(side="left", padx=(8, 0))
        self.detail_label = ttk.Label(pill, text="", style="Muted.TLabel", anchor="e")
        self.detail_label.pack(side="right")

    def _build_profiles_card(self, parent, row: int) -> None:
        card = tk.Frame(parent, bg=CARD, highlightbackground=BORDER, highlightthickness=1)
        card.grid(row=row, column=0, sticky="nsew", pady=(12, 0))
        inner = ttk.Frame(card, style="Card.TFrame", padding=(16, 12, 16, 12))
        inner.pack(fill="both", expand=True)
        inner.columnconfigure(0, weight=1)
        inner.rowconfigure(2, weight=1)

        head = ttk.Frame(inner, style="Card.TFrame")
        head.grid(row=0, column=0, sticky="ew")
        head.columnconfigure(1, weight=1)
        self.lbl_profiles = ttk.Label(head, text=tr("profiles_title"), style="Section.TLabel")
        self.lbl_profiles.grid(row=0, column=0, sticky="w")
        self.count_label = ttk.Label(head, text="", style="Muted.TLabel")
        self.count_label.grid(row=0, column=1, sticky="w", padx=(10, 0))
        self.btn_refresh = ttk.Button(
            head, text=tr("refresh"), style="Ghost.TButton", command=self.action_refresh
        )
        self.btn_refresh.grid(row=0, column=2, sticky="e")

        ttk.Separator(inner, orient="horizontal").grid(row=1, column=0, sticky="ew", pady=(8, 0))

        wrap = ttk.Frame(inner, style="Card.TFrame")
        wrap.grid(row=2, column=0, sticky="nsew", pady=(8, 0))
        wrap.columnconfigure(0, weight=1)
        wrap.rowconfigure(0, weight=1)

        columns = ("name", "playtime", "modified", "status")
        self.tree = ttk.Treeview(
            wrap,
            columns=columns,
            show="headings",
            selectmode="browse",
            style="Profiles.Treeview",
        )
        headings = {
            "name": tr("col_profile"),
            "playtime": tr("col_playtime"),
            "modified": tr("col_modified"),
            "status": tr("col_status"),
        }
        for key in columns:
            self.tree.heading(key, text=headings[key], anchor="w")
        self.tree.column("name", width=300, minwidth=180, stretch=True, anchor="w")
        self.tree.column("playtime", width=130, minwidth=100, stretch=False, anchor="w")
        self.tree.column("modified", width=170, minwidth=140, stretch=False, anchor="w")
        self.tree.column("status", width=120, minwidth=90, stretch=False, anchor="w")
        self.tree.tag_configure("active", background=ROW_ACTIVE)
        self.tree.tag_configure("missing", foreground=DANGER)

        scroll = ttk.Scrollbar(wrap, orient="vertical", command=self.tree.yview, style="Vertical.TScrollbar")
        self.tree.configure(yscrollcommand=scroll.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        scroll.grid(row=0, column=1, sticky="ns")
        self.tree.bind("<<TreeviewSelect>>", lambda _event: self._on_select())
        self.tree.bind("<Double-1>", lambda _event: self.action_switch())
        self.tree.bind("<Button-3>", self._on_context_menu)
        self.tree.bind("<App>", self._on_context_menu)

        self.profile_menu = tk.Menu(
            self,
            tearoff=0,
            bg=CARD,
            fg=TEXT,
            activebackground="#E5F1FB",
            activeforeground=TEXT,
            bd=1,
            relief="solid",
            font=(self.font_family, 10),
        )
        self.profile_menu.add_command(label=tr("menu_rename"), command=self.action_rename)
        self.profile_menu.add_separator()
        self.profile_menu.add_command(label=tr("menu_delete"), command=self.action_delete)

    def _update_menu_state(self, slug: str) -> None:
        locked = self.busy or self.game_running
        self.profile_menu.entryconfigure(
            tr("menu_rename"), state="disabled" if locked else "normal"
        )
        self.profile_menu.entryconfigure(
            tr("menu_delete"),
            state="disabled" if locked or slug == self.manager.active_slug else "normal",
        )

    def _on_context_menu(self, event) -> None:
        clicked = self.tree.identify_row(event.y) if event.y else ""
        row = clicked or self.selected_slug()
        if not row or not self.tree.exists(row):
            return
        self.tree.selection_set(row)
        self.tree.focus(row)
        self._update_menu_state(row)
        if clicked:
            x, y = event.x_root, event.y_root
        else:
            box = self.tree.bbox(row, "name")
            if not box:
                return
            x = self.tree.winfo_rootx() + box[0] + 60
            y = self.tree.winfo_rooty() + box[1] + box[3] // 2
        try:
            self.profile_menu.tk_popup(x, y)
        finally:
            self.profile_menu.grab_release()

    def _build_actions_card(self, parent, row: int) -> None:
        card = tk.Frame(parent, bg=CARD, highlightbackground=BORDER, highlightthickness=1)
        card.grid(row=row, column=0, sticky="ew", pady=(12, 0))
        inner = ttk.Frame(card, style="Card.TFrame", padding=(16, 14))
        inner.pack(fill="both", expand=True)
        inner.columnconfigure(0, weight=2)
        inner.columnconfigure(1, weight=1)

        self.btn_switch = ttk.Button(
            inner,
            text=tr("btn_switch"),
            style="Accent.TButton",
            command=self.action_switch,
        )
        self.btn_switch.grid(row=0, column=0, sticky="ew", padx=(0, 8))
        self.btn_launch = ttk.Button(
            inner, text=tr("btn_launch"), style="Secondary.TButton", command=self.action_launch
        )
        self.btn_launch.grid(row=0, column=1, sticky="ew")

        second = ttk.Frame(inner, style="Card.TFrame")
        second.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(8, 0))
        for index in range(3):
            second.columnconfigure(index, weight=1)

        self.btn_create = ttk.Button(
            second, text=tr("btn_create"), style="Secondary.TButton", command=self.action_create
        )
        self.btn_create.grid(row=0, column=0, sticky="ew", padx=(0, 6))
        self.btn_import = ttk.Button(
            second,
            text=tr("btn_import"),
            style="Secondary.TButton",
            command=self.action_import,
        )
        self.btn_import.grid(row=0, column=1, sticky="ew", padx=6)
        self.btn_restore = ttk.Button(
            second, text=tr("btn_restore"), style="Secondary.TButton", command=self.action_restore
        )
        self.btn_restore.grid(row=0, column=2, sticky="ew", padx=(6, 0))

    def _build_status_bar(self, parent, row: int) -> None:
        bar = ttk.Frame(parent, style="App.TFrame")
        bar.grid(row=row, column=0, sticky="ew", pady=(10, 0))
        bar.columnconfigure(0, weight=1)
        self.status_label = ttk.Label(bar, text=tr("ready"), style="Status.TLabel")
        self.status_label.grid(row=0, column=0, sticky="w")
        ttk.Label(bar, text=f"v{APP_VERSION}", style="Status.TLabel").grid(row=0, column=1, sticky="e")

    # -- state -------------------------------------------------------------

    def set_status(self, text: str, kind: str = "info") -> None:
        colors = {"info": MUTED, "ok": SUCCESS, "error": DANGER, "busy": ACCENT}
        self.status_kind = kind
        self.status_label.configure(text=text, foreground=colors.get(kind, MUTED))

    def report_callback_exception(self, exc, value, traceback) -> None:  # noqa: A003
        write_crash_log(value)
        try:
            messagebox.showerror(APP_NAME, f"{value}\n\n{tr('msg_crash_details')}")
        except Exception:
            pass

    def selected_slug(self):
        selection = self.tree.selection()
        return selection[0] if selection else None

    def _on_select(self) -> None:
        slug = self.selected_slug()
        self._update_controls()
        if not slug:
            return
        row = next((r for r in self.manager.profile_rows() if r["slug"] == slug), None)
        if row:
            self.set_status(
                tr(
                    "selected_info",
                    name=row["name"],
                    files=row["files"],
                    size=human_size(row["bytes"]),
                ),
                "info",
            )

    def refresh_all(self) -> None:
        self.refresh_profiles()
        self._update_pill()
        self._update_controls()

    def refresh_profiles(self) -> None:
        previous = self.selected_slug()
        rows = self.manager.profile_rows()
        self.tree.delete(*self.tree.get_children())
        for row in rows:
            self.tree.insert(
                "",
                "end",
                iid=row["slug"],
                values=(row["name"], row["playtime"], row["modified"], row["status"]),
                tags=(row["tag"],),
            )
        self.count_label.configure(
            text=tr("count_one" if len(rows) == 1 else "count_many", n=len(rows))
        )
        active = self.manager.active_slug
        if previous and self.tree.exists(previous):
            self.tree.selection_set(previous)
        elif active and self.tree.exists(active):
            self.tree.selection_set(active)
        elif rows:
            self.tree.selection_set(rows[0]["slug"])
        self._update_controls()

    def _update_pill(self) -> None:
        valid = self.manager.is_valid()
        if not valid:
            color, text, detail = MUTED, tr("pill_no_folder"), ""
        elif self.game_running:
            color = DANGER
            text = tr("pill_running")
            detail = self._pill_detail()
        else:
            color = SUCCESS
            text = tr("pill_closed")
            detail = self._pill_detail()
        self.pill_dot.itemconfig(self.pill_id, fill=color)
        self.pill_label.configure(text=text)
        self.detail_label.configure(text=detail)

    def _pill_detail(self) -> str:
        manager = self.manager
        if not manager.account_id:
            return tr("pill_no_save")
        profile = manager.profile_by_slug(manager.active_slug or "")
        name = (profile or {}).get("name")
        if not name:
            return human_playtime(manager.active_playtime())
        return f"{name}  ·  {human_playtime(manager.active_playtime())}"

    def _update_controls(self) -> None:
        valid = self.manager.is_valid()
        running = self.game_running
        busy = self.busy
        slug = self.selected_slug()
        active = self.manager.active_slug
        writable = valid and not running and not busy

        self.btn_switch.configure(
            state="normal" if writable and slug and slug != active else "disabled"
        )
        launch_ready = valid and not running
        self.btn_launch.configure(
            style="Launch.TButton" if launch_ready else "Secondary.TButton",
            state="normal" if launch_ready and not busy else "disabled",
        )
        self.btn_create.configure(state="normal" if writable else "disabled")
        self.btn_import.configure(state="normal" if writable else "disabled")
        self.btn_restore.configure(state="normal" if writable else "disabled")

    def _poll(self) -> None:
        running = is_game_running()
        if running != self.game_running:
            self.game_running = running
            self._update_pill()
            self._update_controls()
            if running:
                self.set_status(tr("msg_game_started"), "busy")
            else:
                self.set_status(tr("msg_game_closed"), "ok")
        self.after(1500, self._poll)

    # -- task runner -------------------------------------------------------

    def _run(self, message: str, work, done) -> None:
        if self.busy:
            return
        self.busy = True
        self.set_status(message, "busy")
        self.configure(cursor="watch")
        self._update_controls()

        def worker() -> None:
            # Never touch Tk from this thread: hand the result to the main loop.
            try:
                result = work()
            except Exception as exc:  # noqa: BLE001 - reported to the user
                self._results.put((None, exc, done))
            else:
                self._results.put((result, None, done))

        threading.Thread(target=worker, daemon=True).start()

    def _drain_results(self) -> None:
        while True:
            try:
                result, error, done = self._results.get_nowait()
            except queue.Empty:
                break
            self._finish(result, error, done)
        self.after(40, self._drain_results)

    def _finish(self, result, error, done) -> None:
        self.busy = False
        self.configure(cursor="")
        self._update_controls()
        if error is not None:
            self.set_status(str(error), "error")
            messagebox.showerror(APP_NAME, str(error))
            return
        done(result, None)

    def _on_close(self) -> None:
        if self.busy:
            messagebox.showinfo(APP_NAME, tr("msg_close_busy"))
            return
        self.destroy()

    def _after_change(self, result, error=None) -> None:
        if error is not None:
            return
        self.refresh_all()
        if result:
            self.set_status(str(result), "ok")

    # -- actions -----------------------------------------------------------

    def action_refresh(self) -> None:
        self.refresh_all()
        self.set_status(tr("refreshed"), "ok")

    def action_settings(self) -> None:
        dialog = SettingsDialog(
            self, self.manager.language(), self.manager.launch_mode()
        )
        if not dialog.result:
            return
        code, mode = dialog.result
        try:
            self.manager.set_language(code)
            self.manager.set_launch_mode(mode)
        except OSError as exc:
            messagebox.showerror(APP_NAME, str(exc))
            return
        self._apply_language(code)

    def _apply_language(self, code: str) -> None:
        set_language(code)
        self.subtitle_label.configure(text=tr("subtitle"))
        self.btn_settings.configure(text=f"⚙ {tr('settings')}")
        self.btn_browse.configure(text=tr("browse"))
        self.btn_refresh.configure(text=tr("refresh"))
        self.lbl_profiles.configure(text=tr("profiles_title"))
        for column, key in (
            ("name", "col_profile"),
            ("playtime", "col_playtime"),
            ("modified", "col_modified"),
            ("status", "col_status"),
        ):
            self.tree.heading(column, text=tr(key))
        self.profile_menu.entryconfigure(0, label=tr("menu_rename"))
        self.profile_menu.entryconfigure(2, label=tr("menu_delete"))
        self.btn_switch.configure(text=tr("btn_switch"))
        self.btn_launch.configure(text=tr("btn_launch"))
        self.btn_create.configure(text=tr("btn_create"))
        self.btn_import.configure(text=tr("btn_import"))
        self.btn_restore.configure(text=tr("btn_restore"))
        self.refresh_all()
        self.set_status(tr("msg_settings_saved"), "ok")

    def apply_path_from_entry(self) -> None:
        text = self.var_path.get().strip().strip('"')
        if not text:
            return
        try:
            self.manager.set_game_dir(Path(text))
        except SaveError as exc:
            self.set_status(str(exc), "error")
            messagebox.showerror(APP_NAME, str(exc))
            self._update_pill()
            return
        self.var_path.set(str(self.manager.game_dir))
        note = self.manager.ensure_registered()
        self.refresh_all()
        if note:
            self.set_status(note.capitalize() + ".", "ok")
        else:
            self.set_status(tr("msg_loaded", name=self.manager.game_dir.name), "ok")

    def action_browse(self) -> None:
        initial = self.var_path.get().strip() or None
        selected = filedialog.askdirectory(
            title=tr("dlg_pick_folder"), initialdir=initial, mustexist=True
        )
        if not selected:
            return
        self.var_path.set(selected)
        self.apply_path_from_entry()

    def action_switch(self) -> None:
        slug = self.selected_slug()
        if not slug or slug == self.manager.active_slug:
            return
        profile = self.manager.profile_by_slug(slug)
        store = self.manager.store_dir(slug)
        is_empty = not dir_stats(store)[0]
        warning = tr("dlg_switch_empty") if is_empty else ""
        if not messagebox.askokcancel(
            tr("dlg_switch_title"),
            tr("dlg_switch_body", name=profile["name"]) + warning,
        ):
            return
        self._run(tr("act_switching"), lambda: self.manager.switch_to(slug), self._after_change)

    def action_rename(self) -> None:
        slug = self.selected_slug()
        if not slug:
            return
        profile = self.manager.profile_by_slug(slug)
        if not profile:
            return
        dialog = NameDialog(
            self,
            tr("dlg_rename_title"),
            tr("dlg_rename_label"),
            profile.get("name") or slug,
        )
        if not dialog.result:
            return
        name, _unused = dialog.result
        self._run(
            tr("act_renaming"),
            lambda: self.manager.rename_profile(slug, name),
            self._after_change,
        )

    def action_delete(self) -> None:
        slug = self.selected_slug()
        if not slug:
            return
        profile = self.manager.profile_by_slug(slug)
        if not profile:
            return
        if slug == self.manager.active_slug:
            messagebox.showinfo(APP_NAME, tr("dlg_delete_active"))
            return
        if not messagebox.askokcancel(
            tr("dlg_delete_title"),
            tr("dlg_delete_body", name=profile["name"]),
        ):
            return
        self._run(
            tr("act_deleting"),
            lambda: self.manager.delete_profile(slug),
            self._after_change,
        )

    def action_create(self) -> None:
        dialog = NameDialog(
            self,
            tr("dlg_create_title"),
            tr("dlg_create_label"),
            "",
            checkbox=tr("dlg_create_copy"),
        )
        if not dialog.result:
            return
        name, copy_current = dialog.result
        self._run(
            tr("act_creating"),
            lambda: self.manager.create_profile(name, copy_current),
            self._after_change,
        )

    def action_import(self) -> None:
        selected = filedialog.askdirectory(title=tr("dlg_import_pick"), mustexist=True)
        if not selected:
            return

        def detect():
            root = find_save_root(Path(selected))
            if not root:
                raise SaveError(tr("err_no_save_found"))
            return root

        def found(root, error):
            if error is not None:
                self.set_status(str(error), "error")
                messagebox.showerror(APP_NAME, str(error))
                return
            info = self.manager.summarize(root)
            dialog = NameDialog(
                self,
                tr("dlg_import_title"),
                tr(
                    "dlg_import_found",
                    files=info["files"],
                    size=info["size"],
                    slots=info["slots"],
                ),
                tr("dlg_import_default"),
            )
            if not dialog.result:
                return
            name, _unused = dialog.result
            if not messagebox.askokcancel(
                tr("dlg_import_title"), tr("dlg_import_confirm", name=name)
            ):
                return
            self._run(
                tr("act_importing"),
                lambda: self.manager.import_save(root, name),
                self._after_change,
            )

        self._run(tr("act_looking"), detect, found)

    def action_restore(self) -> None:
        backups = self.manager.list_backups()
        if not backups:
            messagebox.showinfo(APP_NAME, tr("msg_no_backups"))
            return
        dialog = BackupDialog(self, backups)
        if not dialog.result:
            return
        chosen = dialog.result
        if not messagebox.askokcancel(
            tr("dlg_restore_pick"),
            tr("dlg_restore_confirm", label=chosen["label"]),
        ):
            return
        self._run(
            tr("act_restoring"),
            lambda: self.manager.restore_backup(chosen["path"]),
            self._after_change,
        )

    def action_launch(self) -> None:
        try:
            self.manager.launch_game()
        except Exception as exc:  # noqa: BLE001
            self.set_status(str(exc), "error")
            messagebox.showerror(APP_NAME, str(exc))
            return
        self.set_status(tr("msg_game_launched"), "ok")
        self.after(800, self._poll)
        mode = self.manager.launch_mode()
        if mode == "minimize":
            self.after(500, self.iconify)
        elif mode == "close":
            self.after(500, self.destroy)


class NameDialog(tk.Toplevel):
    def __init__(self, parent, title: str, message: str, default: str = "", checkbox: str | None = None):
        super().__init__(parent)
        self.result = None
        self.title(title)
        self.configure(bg=CARD)
        self.resizable(False, False)
        self.transient(parent)

        body = ttk.Frame(self, style="Card.TFrame", padding=(20, 18))
        body.pack(fill="both", expand=True)
        ttk.Label(body, text=message, style="Card.TLabel", wraplength=430, justify="left").pack(
            anchor="w"
        )
        self.var_name = tk.StringVar(value=default)
        entry = ttk.Entry(body, textvariable=self.var_name, style="Path.TEntry", width=46)
        entry.pack(fill="x", pady=(12, 0))
        self.var_check = tk.BooleanVar(value=False)
        if checkbox:
            ttk.Checkbutton(
                body, text=checkbox, variable=self.var_check, style="Card.TCheckbutton"
            ).pack(anchor="w", pady=(10, 0))

        row = ttk.Frame(body, style="Card.TFrame")
        row.pack(fill="x", pady=(18, 0))
        ttk.Button(
            row, text=tr("btn_cancel"), style="Secondary.TButton", command=self.cancel
        ).pack(side="right")
        ttk.Button(row, text=tr("btn_ok"), style="Accent.TButton", command=self.ok).pack(
            side="right", padx=(0, 8)
        )

        self.bind("<Return>", lambda _event: self.ok())
        self.bind("<Escape>", lambda _event: self.cancel())
        self.protocol("WM_DELETE_WINDOW", self.cancel)
        entry.focus_set()
        entry.select_range(0, "end")
        self._center(parent)
        self.grab_set()
        self.wait_window(self)

    def _center(self, parent) -> None:
        self.update_idletasks()
        width, height = self.winfo_width(), self.winfo_height()
        x = parent.winfo_rootx() + (parent.winfo_width() - width) // 2
        y = parent.winfo_rooty() + (parent.winfo_height() - height) // 3
        self.geometry(f"+{max(x, 0)}+{max(y, 0)}")

    def ok(self) -> None:
        name = self.var_name.get().strip()
        if not name:
            self.bell()
            return
        self.result = (name, bool(self.var_check.get()))
        self.destroy()

    def cancel(self) -> None:
        self.result = None
        self.destroy()


class SettingsDialog(tk.Toplevel):
    def __init__(self, parent, language: str, launch_mode: str):
        super().__init__(parent)
        self.result = None
        self.title(tr("dlg_settings_title"))
        self.configure(bg=CARD)
        self.resizable(False, False)
        self.transient(parent)

        body = ttk.Frame(self, style="Card.TFrame", padding=(20, 18))
        body.pack(fill="both", expand=True)

        ttk.Label(body, text=tr("set_language"), style="Section.TLabel").pack(anchor="w")
        self.var_lang = tk.StringVar(value=LANGUAGE_NAMES.get(language, "English"))
        lang_box = ttk.Combobox(
            body,
            textvariable=self.var_lang,
            values=[LANGUAGE_NAMES[code] for code in LANGUAGES],
            state="readonly",
            width=32,
            style="Card.TCombobox",
            font=(parent.font_family, 10),
        )
        lang_box.pack(fill="x", pady=(6, 0))
        ttk.Label(body, text=tr("set_language_hint"), style="Muted.TLabel").pack(
            anchor="w", pady=(4, 0)
        )

        ttk.Separator(body, orient="horizontal").pack(fill="x", pady=(16, 12))

        ttk.Label(body, text=tr("set_launch"), style="Section.TLabel").pack(anchor="w")
        self.var_mode = tk.StringVar(value=launch_mode)
        for value, key in (
            ("keep", "opt_keep"),
            ("minimize", "opt_minimize"),
            ("close", "opt_close"),
        ):
            ttk.Radiobutton(
                body,
                text=tr(key),
                value=value,
                variable=self.var_mode,
                style="Card.TRadiobutton",
            ).pack(anchor="w", pady=(6, 0))

        row = ttk.Frame(body, style="Card.TFrame")
        row.pack(fill="x", pady=(20, 0))
        ttk.Button(row, text=tr("btn_cancel"), style="Secondary.TButton", command=self.cancel).pack(
            side="right"
        )
        ttk.Button(row, text=tr("btn_save"), style="Accent.TButton", command=self.ok).pack(
            side="right", padx=(0, 8)
        )

        self.bind("<Return>", lambda _event: self.ok())
        self.bind("<Escape>", lambda _event: self.cancel())
        self.protocol("WM_DELETE_WINDOW", self.cancel)
        self._center(parent)
        self.grab_set()
        self.wait_window(self)

    def _center(self, parent) -> None:
        self.update_idletasks()
        width, height = self.winfo_width(), self.winfo_height()
        x = parent.winfo_rootx() + (parent.winfo_width() - width) // 2
        y = parent.winfo_rooty() + (parent.winfo_height() - height) // 3
        self.geometry(f"+{max(x, 0)}+{max(y, 0)}")

    def ok(self) -> None:
        name = self.var_lang.get()
        code = next(
            (c for c, label in LANGUAGE_NAMES.items() if label == name),
            LANGUAGE,
        )
        self.result = (code, self.var_mode.get())
        self.destroy()

    def cancel(self) -> None:
        self.result = None
        self.destroy()


class BackupDialog(tk.Toplevel):
    def __init__(self, parent, items: list[dict]):
        super().__init__(parent)
        self.result = None
        self.items = items
        self.title(tr("dlg_restore_title"))
        self.configure(bg=CARD)
        self.resizable(True, True)
        self.transient(parent)
        self.geometry("620x420")
        self.minsize(540, 320)

        body = ttk.Frame(self, style="Card.TFrame", padding=(18, 16))
        body.pack(fill="both", expand=True)
        body.columnconfigure(0, weight=1)
        body.rowconfigure(1, weight=1)

        ttk.Label(
            body,
            text=tr("dlg_restore_hint"),
            style="Card.TLabel",
        ).grid(row=0, column=0, sticky="w", pady=(0, 10))

        wrap = ttk.Frame(body, style="Card.TFrame")
        wrap.grid(row=1, column=0, sticky="nsew")
        wrap.columnconfigure(0, weight=1)
        wrap.rowconfigure(0, weight=1)

        self.tree = ttk.Treeview(
            wrap,
            columns=("when", "source", "size"),
            show="headings",
            selectmode="browse",
            style="Profiles.Treeview",
        )
        for key, label, width in (
            ("when", tr("col_backup"), 280),
            ("source", tr("col_source"), 120),
            ("size", tr("col_size"), 140),
        ):
            self.tree.heading(key, text=label, anchor="w")
            self.tree.column(key, width=width, stretch=(key == "when"), anchor="w")
        scroll = ttk.Scrollbar(wrap, orient="vertical", command=self.tree.yview, style="Vertical.TScrollbar")
        self.tree.configure(yscrollcommand=scroll.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        scroll.grid(row=0, column=1, sticky="ns")

        for index, item in enumerate(items):
            self.tree.insert(
                "",
                "end",
                iid=str(index),
                values=(item["label"], item["kind"], human_size(item["size"])),
            )
        if items:
            self.tree.selection_set("0")
        self.tree.bind("<Double-1>", lambda _event: self.ok())

        row = ttk.Frame(body, style="Card.TFrame")
        row.grid(row=2, column=0, sticky="ew", pady=(14, 0))
        ttk.Button(
            row, text=tr("btn_cancel"), style="Secondary.TButton", command=self.cancel
        ).pack(side="right")
        ttk.Button(row, text=tr("btn_restore_now"), style="Accent.TButton", command=self.ok).pack(
            side="right", padx=(0, 8)
        )

        self.bind("<Escape>", lambda _event: self.cancel())
        self.protocol("WM_DELETE_WINDOW", self.cancel)
        self.update_idletasks()
        x = parent.winfo_rootx() + (parent.winfo_width() - self.winfo_width()) // 2
        y = parent.winfo_rooty() + (parent.winfo_height() - self.winfo_height()) // 3
        self.geometry(f"+{max(x, 0)}+{max(y, 0)}")
        self.grab_set()
        self.wait_window(self)

    def ok(self) -> None:
        selection = self.tree.selection()
        if not selection:
            self.bell()
            return
        self.result = self.items[int(selection[0])]
        self.destroy()

    def cancel(self) -> None:
        self.result = None
        self.destroy()


# ---------------------------------------------------------------------------
# Self test (sandbox only, never touches a real install)
# ---------------------------------------------------------------------------


def _fake_save(root: Path, marker: bytes) -> None:
    root.mkdir(parents=True, exist_ok=True)
    (root / "slot_00").mkdir(exist_ok=True)
    (root / "slot_00" / "progress.sav").write_bytes(b"PROGRESS-" + marker)
    (root / "slot_00" / "caption.sav").write_bytes(b"CAPTION-" + marker)
    (root / "slot_00" / "footprint.sav").write_bytes(b"FOOTPRINT-" + marker)
    (root / "slot_01").mkdir(exist_ok=True)
    (root / "slot_01" / "progress.sav").write_bytes(b"PROGRESS1-" + marker)
    (root / "album").mkdir(exist_ok=True)
    (root / "album" / "000_Photo.jpg").write_bytes(b"JPEG-" + marker)
    (root / "storage").mkdir(exist_ok=True)
    (root / "storage" / "CacheStorageKey.dat").write_bytes(b"KEY")
    (root / "option.sav").write_bytes(b"OPTION-" + marker)


def run_selftest() -> int:
    sandbox = Path(tempfile.mkdtemp(prefix="totk-saves-selftest-"))
    failures = 0

    def check(condition, message: str) -> None:
        nonlocal failures
        print(("PASS " if condition else "FAIL ") + message)
        if not condition:
            failures += 1

    try:
        game = sandbox / "game"
        tool = sandbox / "tool"
        account_id = "4b0d72f3440daa99e2e70d122871b592"
        (game / "profile" / "save").mkdir(parents=True)
        (game / "totk.exe").write_bytes(b"")
        account = game / "profile" / "save" / account_id
        _fake_save(account, b"MAIN")
        (game / "profile" / "playtime.txt").write_text("total_seconds 7200\n", encoding="utf-8")
        _fake_save(game / "profile" / "save-tx" / "work", b"STALE")
        _fake_save(game / "profile" / "save-backup" / "20260101-000000-000", b"OLD")

        manager = SaveManager(tool, data_dir=tool / "data")
        set_language("en")
        manager.set_game_dir(game)
        manager.ensure_registered()
        check(manager.account_id == account_id, "detects the account folder")
        check(manager.active_slug == "main-profile", "registers the existing save as Main Profile")
        check(len(manager.store["profiles"]) == 1, "registers exactly one profile")
        check(
            not (tool / "data" / "profiles" / "main-profile").exists(),
            "first open does not copy or alter the save",
        )
        check(manager.read_playtime() == 7200, "reads playtime from playtime.txt")

        manager.create_profile("Second", copy_current=False)
        check(len(manager.store["profiles"]) == 2, "creates a second profile")

        message = manager.switch_to("second")
        check("Switched" in message, "switch reports success")
        check(not any(manager.live_dir.iterdir()), "switching to an empty profile clears the live save")
        check(any((tool / "data" / "backups").iterdir()), "switch creates a timestamped backup")
        check(not (game / "profile" / "save-tx").exists(), "switch quarantines profile/save-tx")
        check(
            any("save-tx" in p.name for p in (tool / "data" / "backups").iterdir()),
            "save-tx is kept in the backup folder",
        )

        check(manager.active_playtime() == 0, "a new profile starts its own playtime at zero")
        check(
            manager.profile_by_slug("main-profile")["playtime_seconds"] == 7200,
            "stored playtime belongs to the profile, not to the install",
        )
        (game / "profile" / "playtime.txt").write_text("total_seconds 10800\n", encoding="utf-8")
        check(manager.active_playtime() == 3600, "playtime counts only the active profile")

        yuzu = sandbox / "yuzu" / "nand" / "user" / "save" / "0000000000000000" / TITLE_ID
        _fake_save(yuzu, b"IMPORTED")
        found = find_save_root(sandbox / "yuzu")
        check(found == yuzu, "finds a Yuzu-style save root")
        manager.import_save(sandbox / "yuzu", "Imported")
        check(
            (manager.live_dir / "slot_00" / "progress.sav").read_bytes() == b"PROGRESS-IMPORTED",
            "import copies the save into the live folder",
        )
        check(manager.active_slug == "imported", "import becomes the active profile")

        manager.switch_to("main-profile")
        check(
            (manager.live_dir / "slot_00" / "progress.sav").read_bytes() == b"PROGRESS-MAIN",
            "switching back restores the original save",
        )
        check(
            manager.active_playtime() == 7200,
            "switching back resumes the profile's own playtime",
        )

        backups = manager.list_backups()
        check(len(backups) >= 3, "lists tool and TotK Recomp backups")
        check(any(b["kind"] == "TotK Recomp" for b in backups), "includes TotK Recomp backups")
        oldest_tool = [b for b in backups if b["kind"] == "Save Manager"][-1]
        manager.restore_backup(oldest_tool["path"])
        check(
            tree_manifest(manager.live_dir) == tree_manifest(oldest_tool["path"]),
            "restored tree matches the backup byte for byte",
        )
        check(not (game / "profile" / "save-tx").exists(), "restore quarantines profile/save-tx")

        partial = tool / "data" / "backups" / "19990101-000000-before-switch"
        (partial / "save").mkdir(parents=True)
        (partial / "save" / "option.sav").write_bytes(b"HALF")
        check(
            all("19990101" not in b["label"] for b in manager.list_backups()),
            "ignores an unfinished backup",
        )

        # Simulate a crash in the middle of a switch: the live folder was renamed
        # away and a staging copy was left behind.
        interrupted = manager.save_root / ".totk-saves-old-19990101-000000"
        manager.live_dir.rename(interrupted)
        stale = manager.save_root / ".totk-saves-staging-19990101-000000"
        stale.mkdir()
        (stale / "junk.txt").write_bytes(b"junk")
        note = manager.recover_pending()
        check(manager.live_dir.is_dir(), "recovers the live save after an interrupted switch")
        check(bool(note), "reports the recovery")
        check(not interrupted.exists() and not stale.exists(), "removes the leftovers")

        stored = manager.store_dir("main-profile")
        moved = manager.profiles_dir / ".main-profile.old"
        stored.rename(moved)
        note = manager.recover_pending()
        check(stored.is_dir(), "recovers a stored profile after an interrupted store")

        message = manager.rename_profile("second", "Second World")
        check(manager.profile_by_slug("second")["name"] == "Second World", "renames a profile")
        check("Renamed" in message, "rename reports success")
        check(
            (tool / "data" / "profiles" / "second").is_dir(),
            "renaming keeps the profile folder in place",
        )
        try:
            manager.rename_profile("second", "Main Profile")
            duplicate_blocked = False
        except SaveError:
            duplicate_blocked = True
        check(duplicate_blocked, "refuses a name that is already taken")

        try:
            manager.delete_profile("main-profile")
            active_blocked = False
        except SaveError:
            active_blocked = True
        check(active_blocked, "refuses to delete the profile in use")
        check(
            manager.profile_by_slug("main-profile") is not None,
            "the profile in use is still registered",
        )

        message = manager.delete_profile("second")
        check(manager.profile_by_slug("second") is None, "deletes a stored profile")
        check(not (tool / "data" / "profiles" / "second").exists(), "removes the profile folder")
        check(
            any("deleted-second" in b["label"] for b in manager.list_backups()),
            "keeps a deleted profile in Restore Backup",
        )
        check("Restore Backup" in message, "delete explains how to get it back")

        # The live folder must keep the account name the port expects.
        check(manager.live_dir.name == account_id, "live folder keeps the account id")
        check(
            all(not child.name.startswith(".totk-saves-") for child in manager.save_root.iterdir()),
            "no staging folders are left behind",
        )

        manager.set_language("pt")
        check(manager.language() == "pt", "remembers the chosen language")
        set_language("pt")
        check(tr("refresh") == "Atualizar", "translates the interface")
        manager.set_launch_mode("minimize")
        check(manager.launch_mode() == "minimize", "remembers what to do after launching")
        reopened = SaveManager(tool, data_dir=tool / "data")
        check(
            reopened.language() == "pt" and reopened.launch_mode() == "minimize",
            "settings are stored in config.json",
        )
        set_language("en")

        print("")
        print(f"{'ALL CHECKS PASSED' if failures == 0 else str(failures) + ' CHECK(S) FAILED'}")
        return 0 if failures == 0 else 1
    finally:
        shutil.rmtree(sandbox, ignore_errors=True)


def run_smoke(tool_dir: Path, data_dir: Path | None, game_dir: Path | None) -> int:
    enable_dpi()
    app = App(tool_dir, data_dir=data_dir, game_dir=game_dir)
    app.update_idletasks()
    app.update()
    rows = len(app.tree.get_children())
    print(f"SMOKE OK window={app.winfo_width()}x{app.winfo_height()} rows={rows}")
    app.destroy()
    return 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=f"{APP_NAME} {APP_VERSION}")
    parser.add_argument("--game", help="TotK Recomp folder to open on start")
    parser.add_argument("--data-dir", help="Override the data folder (testing)")
    parser.add_argument("--selftest", action="store_true", help="Run the sandbox test suite")
    parser.add_argument("--smoke", action="store_true", help="Build the window once and exit")
    parser.add_argument("--version", action="version", version=f"{APP_NAME} {APP_VERSION}")
    args = parser.parse_args(argv)

    if args.selftest:
        return run_selftest()

    if TK_IMPORT_ERROR is not None:
        print(
            "This Python is missing its window toolkit (tkinter).\n"
            "Use the \"python\" folder that came with the tool, or install Python from python.org.",
            file=sys.stderr,
        )
        return 2

    tool_dir = app_root()
    data_dir = Path(args.data_dir) if args.data_dir else None
    game_dir = Path(args.game) if args.game else None

    if args.smoke:
        return run_smoke(tool_dir, data_dir, game_dir)

    enable_dpi()
    try:
        app = App(tool_dir, data_dir=data_dir, game_dir=game_dir)
    except Exception as exc:  # noqa: BLE001 - last resort before the window exists
        write_crash_log(exc)
        try:
            messagebox.showerror(APP_NAME, f"Could not start:\n{exc}\n\nSee crash.log.")
        except Exception:
            pass
        return 1
    app.mainloop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
