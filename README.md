# AKmoji — Production Linux Installation & Packaging

I want to transform AKmoji from a Python project that users manually execute into a properly installable Linux desktop application.

The application must behave like a normal Linux utility.

Users must never need to know the Python executable path or manually execute main.py after installation.

## 1. Application executable

Create a proper system executable:

```bash
akmoji
```

Requirements:
- Running `akmoji` launches the application.
- Running it again should activate the existing application instance rather than create duplicate windows.
- Use Gtk.Application single-instance functionality.
- Preserve existing application behaviour.
- Do not require users to execute Python commands.

## 2. Installation layout

Use a conventional Linux filesystem layout.

```text
/usr/bin/akmoji
/usr/lib/akmoji/
    main.py
    app/
    engine/
    integrations/
    database/

/usr/share/applications/akmoji.desktop

/usr/share/icons/hicolor/
    scalable/apps/akmoji.svg

/usr/share/metainfo/
    io.github.aks1727.AKmoji.metainfo.xml
```

Store user-specific data in:

```text
~/.local/share/akmoji/
```

Store configuration in an appropriate XDG configuration directory.

Never store user data inside the system installation directory.

## 3. Desktop integration

Create a valid desktop entry.

Requirements:
- Application name: AKmoji.
- Executable: akmoji.
- Proper icon.
- No terminal window.
- Correct application categories.
- Application launcher integration.
- Correct application ID.
- Proper application metadata.

The application must appear in GNOME, KDE and other compatible desktop application menus.

## 4. Keyboard shortcut integration

Users should be able to configure a global shortcut using:

```text
Command: akmoji
Shortcut: Ctrl + Alt + E
```

Document configuration for GNOME, KDE and XFCE.

Do not require a Python path.

Investigate whether desktop-specific shortcut registration can be automated safely.

Do not claim universal automatic shortcut registration because desktop environments have different shortcut APIs and permissions.

The application should launch on demand. Do not introduce an unnecessary background daemon.

## 5. Native packaging

Prepare distributable packages.

### Fedora / RPM

Build an RPM package installable using:

```bash
sudo dnf install ./akmoji-0.0.1-1.noarch.rpm
```

### Ubuntu / Debian

Build a DEB package installable using:

```bash
sudo apt install ./akmoji_0.0.1_all.deb
```

Ensure package dependencies are correctly declared.

Use system-provided Python, PyGObject, GTK4 and Libadwaita dependencies where appropriate.

Do not bundle an unnecessary Python runtime.

### Arch Linux

Provide a PKGBUILD.

## 6. Flatpak preparation

Prepare Flatpak packaging separately.

Investigate:
- GTK4 runtime.
- Libadwaita runtime.
- Python dependencies.
- Desktop integration.
- Required device access for /dev/uinput.
- Wayland and X11 permissions.

Do not compromise the application's security by requesting excessive permissions without justification.

Document any integration limitations caused by sandboxing.

## 7. AppImage

Evaluate AppImage feasibility.

Do not implement it blindly.

GTK4, PyGObject and system input-injection dependencies must be considered.

If reliable packaging is impractical, document why and prioritize RPM, DEB and Flatpak.

## 8. Build and release automation

Create:

```text
packaging/
    desktop/
        akmoji.desktop
    icons/
        akmoji.svg
    metainfo/
        io.github.aks1727.AKmoji.metainfo.xml
    rpm/
    deb/
    arch/
    flatpak/

scripts/
    build-rpm.sh
    build-deb.sh
    install-local.sh
    uninstall-local.sh
```

Also create GitHub Actions workflows to build and validate packages on tagged releases.

## 9. README changes

Rewrite the installation instructions.

The primary user workflow must be:

1. Download the appropriate package.
2. Install it through the system package manager.
3. Open AKmoji from the application launcher.
4. Configure the global shortcut once using the command `akmoji`.
5. Use the shortcut whenever emojis are needed.

Do not instruct users to run:

```bash
python3 main.py
```

Do not instruct users to locate the Python script using realpath.

Keep developer instructions in a separate development section.

Document uninstall commands and dependencies.

## 10. Testing

Verify:

- Package installation.
- Package removal.
- Desktop launcher visibility.
- Application icon.
- Executable availability in PATH.
- Single-instance behaviour.
- Keyboard shortcut launch.
- SQLite user-data persistence.
- Existing X11 and Wayland functionality.

Test on Fedora first.

Do not claim Ubuntu, Debian or Arch compatibility until the packages have been built and tested.

## 11. Important development rules

- Inspect the existing repository first.
- Preserve all existing features.
- Do not rewrite the emoji engine.
- Do not break text insertion.
- Do not introduce unnecessary dependencies.
- Follow XDG directory conventions.
- Keep installation and application data separate.
- Make uninstalling clean.
- Do not delete user data during package removal without explicit user consent.

Start by implementing the executable, desktop entry and Fedora RPM packaging. Then implement DEB and Arch packaging.

Provide a summary of all files changed and exact commands to build, install, test and uninstall AKmoji.