import asyncio
import importlib

from pyrogram import idle
from pytgcalls.exceptions import NoActiveGroupCall

import config
from ShrutixMusic import LOGGER, nand, userbot
from ShrutixMusic.core.call import Shruti
from ShrutixMusic.misc import sudo
from ShrutixMusic.plugins import ALL_MODULES
from ShrutixMusic.utils.database import get_banned_users, get_gbanned
from config import BANNED_USERS

# ========== FIX FOR py-tgcalls 0.9.7 ==========
# Import py_tgcalls to patch it
try:
    import py_tgcalls
    
    # Store the original start method
    original_start = py_tgcalls.PyTgCalls.start
    
    async def patched_start(self):
        # Add the missing _is_running attribute
        if not hasattr(self, '_is_running'):
            self._is_running = False
        
        # Only start if not already running
        if not self._is_running:
            self._is_running = True
            # Call the original start method
            return await original_start(self)
        return self
    
    # Apply the patch
    py_tgcalls.PyTgCalls.start = patched_start
    
except ImportError:
    # If py_tgcalls is not found, try pytgcalls
    try:
        import pytgcalls
        
        # Store the original start method
        original_start = pytgcalls.PyTgCalls.start
        
        async def patched_start(self):
            # Add the missing _is_running attribute
            if not hasattr(self, '_is_running'):
                self._is_running = False
            
            # Only start if not already running
            if not self._is_running:
                self._is_running = True
                # Call the original start method
                return await original_start(self)
            return self
        
        # Apply the patch
        pytgcalls.PyTgCalls.start = patched_start
        
    except ImportError:
        LOGGER(__name__).warning("Could not import py_tgcalls or pytgcalls for patching")
# ========== END FIX ==========

async def init():
    if (
        not config.STRING1
        and not config.STRING2
        and not config.STRING3
        and not config.STRING4
        and not config.STRING5
    ):
        LOGGER(__name__).error("Assistant client variables not defined, exiting...")
        exit()
    await sudo()
    try:
        users = await get_gbanned()
        for user_id in users:
            BANNED_USERS.add(user_id)
        users = await get_banned_users()
        for user_id in users:
            BANNED_USERS.add(user_id)
    except:
        pass
    await nand.start()
    for all_module in ALL_MODULES:
        importlib.import_module("ShrutixMusic.plugins" + all_module)
    LOGGER("ShrutixMusic.plugins").info("Successfully Imported Modules...")
    await userbot.start()
    await Shruti.start()
    try:
        await Shruti.stream_call("https://te.legra.ph/file/29f784eb49d230ab62e9e.mp4")
    except NoActiveGroupCall:
        LOGGER("ShrutixMusic").error(
            "Please turn on the videochat of your log group\channel.\n\nStopping Bot..."
        )
        exit()
    except:
        pass
    await Shruti.decorators()
    LOGGER("ShrutixMusic").info(
    "\x53\x68\x72\x75\x74\x69\x78\x20\x4d\x75\x73\x69\x63\x20\x42\x6f\x74\x20\x53\x74\x61\x72\x74\x65\x64\x20\x53\x75\x63\x63\x65\x73\x73\x66\x75\x6c\x6c\x79\x2e\n\n\x44\x6f\x6e'\x74\x20\x66\x6f\x72\x67\x65\x74\x20\x74\x6f\x20\x76\x69\x73\x69\x74\x20\x40\x53\x68\x72\x75\x74\x69\x42\x6f\x74\x73"
)
    await idle()
    await nand.stop()
    await userbot.stop()
    LOGGER("ShrutixMusic").info("Stopping ShrutixMusic Music Bot...")


if __name__ == "__main__":
    asyncio.get_event_loop().run_until_complete(init())
