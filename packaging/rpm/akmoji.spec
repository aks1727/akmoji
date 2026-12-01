
Name:           akmoji
Version:        0.0.1
Release:        1%{?dist}
Summary:        Lightweight Linux emoji picker

License:        MIT
URL:            https://github.com/aks1727/akmoji
Source0:        %{name}-%{version}.tar.gz

BuildArch:      noarch

Requires:       python3
Requires:       python3-gobject
Requires:       gtk4
Requires:       libadwaita
Requires:       ibus

%description
AKmoji is a compact GTK4 and Libadwaita emoji picker
for Linux desktop environments.

%prep
%autosetup -n %{name}-%{version}

%build
:

%install
mkdir -p %{buildroot}%{_libdir}/akmoji
mkdir -p %{buildroot}%{_bindir}
mkdir -p %{buildroot}%{_datadir}/applications
mkdir -p %{buildroot}%{_datadir}/icons/hicolor/scalable/apps

cp -a app database engine integrations main.py \
    %{buildroot}%{_libdir}/akmoji/

install -m 0755 packaging/rpm/akmoji \
    %{buildroot}%{_bindir}/akmoji

install -m 0644 packaging/desktop/akmoji.desktop \
    %{buildroot}%{_datadir}/applications/akmoji.desktop

install -m 0644 packaging/icons/akmoji.svg \
    %{buildroot}%{_datadir}/icons/hicolor/scalable/apps/akmoji.svg

%files
%{_bindir}/akmoji
%{_libdir}/akmoji/
%{_datadir}/applications/akmoji.desktop
%{_datadir}/icons/hicolor/scalable/apps/akmoji.svg

%changelog
* Tue Dec 01 2026 AKS <aks@example.com> - 0.0.1-1
- Initial release
