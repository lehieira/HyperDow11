"""Microsoft Store 2-Tier Provisioner:
Tier 1 (Primary): Native Windows 11 LTSC 2024 `wsreset -i`
Tier 2 (Fallback): Pure Python Official Microsoft DisplayCatalog + FE3 SOAP API (`fe3.delivery.mp.microsoft.com`)
"""

from __future__ import annotations

import datetime
import html
import json
import os
import re
import shutil
import subprocess
import time
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

from hyperdow11.core import (
    get_logger,
    run_powershell,
    safe_download_file,
    safe_http_request,
    verify_microsoft_signature,
)
from hyperdow11.modules.winget import install_appx_package_safe

STORE_PRODUCT_ID = "9WZDNCRFJBMP"
FE3_ENDPOINT = "https://fe3.delivery.mp.microsoft.com/ClientWebService/client.asmx"
FE3_SECURED_ENDPOINT = "https://fe3.delivery.mp.microsoft.com/ClientWebService/client.asmx/secured"
FE3_DEVICE_ATTRIBUTES = (
    "E:BranchReadinessLevel=CBB&amp;DchuNvidiaGrfxExists=1&amp;CurrentBranch=ge_release&amp;"
    "DataVer_RS5=1942&amp;FlightRing=Retail&amp;AttrDataVer=57&amp;InstallLanguage=en-US&amp;"
    "DchuAmdGrfxExists=1&amp;OSUILocale=en-US&amp;InstallationType=Client&amp;FlightingBranchName=&amp;"
    "Version_RS5=10&amp;UpgEx_RS5=Green&amp;GStatus_RS5=2&amp;OSSkuId=48&amp;App=WU&amp;"
    "InstallDate=1700000000&amp;AppVer=10.0.26100.1&amp;OSArchitecture=AMD64&amp;UpdateManagementGroup=2&amp;"
    "IsDeviceRetailDemo=0&amp;IsFlightingEnabled=0&amp;DchuIntelGrfxExists=1&amp;TelemetryLevel=1&amp;"
    "DefaultUserRegion=244&amp;DeferFeatureUpdatePeriodInDays=365&amp;WuClientVer=10.0.26100.1&amp;"
    "PausedFeatureStatus=1&amp;Free=gt64&amp;OSVersion=10.0.26100.1&amp;DeviceFamily=Windows.Desktop"
)


def get_store_status() -> Dict[str, Any]:
    ps_cmd = (
        "$st = Get-AppxPackage -Name 'Microsoft.WindowsStore' -ErrorAction SilentlyContinue | Sort-Object Version -Descending | Select-Object -First 1; "
        "$pu = Get-AppxPackage -Name 'Microsoft.StorePurchaseApp' -ErrorAction SilentlyContinue | Select-Object -First 1; "
        "$xb = Get-AppxPackage -Name 'Microsoft.XboxIdentityProvider' -ErrorAction SilentlyContinue | Select-Object -First 1; "
        "[PSCustomObject]@{ "
        "  store_installed = ($null -ne $st); "
        "  store_version = if ($st) { [string]$st.Version } else { $null }; "
        "  purchase_installed = ($null -ne $pu); "
        "  xbox_id_installed = ($null -ne $xb) "
        "} | ConvertTo-Json -Compress"
    )
    proc = run_powershell(ps_cmd, timeout=45)
    if proc.returncode != 0 or not proc.stdout.strip():
        return {
            "store_installed": False,
            "store_version": None,
            "purchase_installed": False,
            "xbox_id_installed": False,
        }
    return json.loads(proc.stdout.strip())


def invoke_wsreset_install(timeout_seconds: int = 180, poll_interval: int = 5) -> Dict[str, Any]:
    logger = get_logger()
    wsreset = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32" / "wsreset.exe"
    if not wsreset.exists():
        return {"success": False, "method": "wsreset", "error": f"wsreset.exe not found at {wsreset}"}

    logger.log("INFO", "Tier 1: Triggering native Windows 11 Store installer (wsreset -i)...")
    try:
        subprocess.Popen([str(wsreset), "-i"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception as exc:
        return {"success": False, "method": "wsreset", "error": str(exc)}

    elapsed = 0
    while elapsed < timeout_seconds:
        time.sleep(poll_interval)
        elapsed += poll_interval
        status = get_store_status()
        if status.get("store_installed"):
            logger.log("OK", f"Microsoft Store registered via wsreset -i ({status.get('store_version')}) in {elapsed}s.")
            return {
                "success": True,
                "method": "wsreset",
                "version": status.get("store_version"),
                "elapsed_seconds": elapsed,
            }
        if elapsed % 20 == 0:
            logger.log("INFO", f"Waiting for Microsoft Store background install via wsreset -i ({elapsed}s/{timeout_seconds}s)...")

    return {
        "success": False,
        "method": "wsreset",
        "error": f"Timed out waiting for Microsoft.WindowsStore after {timeout_seconds}s.",
    }


def extract_wu_category_id_from_payload(payload: Dict[str, Any]) -> str:
    products = payload.get("Products") or []
    if not products:
        raise ValueError("DisplayCatalog response contained no Products.")

    product = products[0]
    for avail in product.get("DisplaySkuAvailabilities", []):
        sku_props = (avail.get("Sku") or {}).get("Properties") or {}
        fulfillment = sku_props.get("FulfillmentData")
        if isinstance(fulfillment, str) and fulfillment.strip():
            try:
                parsed = json.loads(fulfillment)
                cat_id = parsed.get("WuCategoryId")
                if cat_id:
                    return str(cat_id)
            except json.JSONDecodeError:
                pass
        elif isinstance(fulfillment, dict) and fulfillment.get("WuCategoryId"):
            return str(fulfillment["WuCategoryId"])

        for pkg in sku_props.get("Packages") or []:
            fd = pkg.get("FulfillmentData") or {}
            if isinstance(fd, dict) and fd.get("WuCategoryId"):
                return str(fd["WuCategoryId"])

    raise ValueError("Could not extract WuCategoryId from DisplayCatalog payload.")


def fetch_store_wu_category_id(product_id: str) -> str:
    url = (
        f"https://displaycatalog.mp.microsoft.com/v7.0/products"
        f"?bigIds={product_id}&market=US&languages=en-US&MS-CV=DGU1mcuYo0WMMp+F.1"
    )
    raw = safe_http_request(url, method="GET")
    return extract_wu_category_id_from_payload(json.loads(raw.decode("utf-8")))


def _utc_window() -> Tuple[str, str, str]:
    now = datetime.datetime.now(datetime.timezone.utc)
    created = now.strftime("%Y-%m-%dT%H:%M:%S.000Z")
    expires = (now + datetime.timedelta(minutes=5)).strftime("%Y-%m-%dT%H:%M:%S.000Z")
    return (created, expires, str(uuid.uuid4()))


def build_fe3_get_cookie_soap() -> str:
    created, expires, msg_id = _utc_window()
    return f"""<s:Envelope xmlns:a="http://www.w3.org/2005/08/addressing" xmlns:s="http://www.w3.org/2003/05/soap-envelope">
  <s:Header>
    <a:Action s:mustUnderstand="1">http://www.microsoft.com/SoftwareDistribution/Server/ClientWebService/GetCookie</a:Action>
    <a:MessageID>urn:uuid:{msg_id}</a:MessageID>
    <a:To s:mustUnderstand="1">{FE3_ENDPOINT}</a:To>
    <o:Security s:mustUnderstand="1" xmlns:o="http://docs.oasis-open.org/wss/2004/01/oasis-200401-wss-wssecurity-secext-1.0.xsd">
      <u:Timestamp u:Id="_0" xmlns:u="http://docs.oasis-open.org/wss/2004/01/oasis-200401-wss-wssecurity-utility-1.0.xsd">
        <u:Created>{created}</u:Created>
        <u:Expires>{expires}</u:Expires>
      </u:Timestamp>
      <wuws:WindowsUpdateTicketsToken wsu:id="ClientMSA" xmlns:wsu="http://docs.oasis-open.org/wss/2004/01/oasis-200401-wss-wssecurity-utility-1.0.xsd" xmlns:wuws="http://schemas.microsoft.com/msus/2014/10/WindowsUpdateAuthorization">
        <TicketType Name="MSA" Version="1.0" Policy="MBI_SSL"><user/></TicketType>
      </wuws:WindowsUpdateTicketsToken>
    </o:Security>
  </s:Header>
  <s:Body>
    <GetCookie xmlns="http://www.microsoft.com/SoftwareDistribution/Server/ClientWebService">
      <oldCookie><Expiration>2001-01-01T00:00:00Z</Expiration></oldCookie>
      <lastChange>2001-01-01T00:00:00Z</lastChange>
      <currentTime>{created}</currentTime>
      <protocolVersion>1.81</protocolVersion>
    </GetCookie>
  </s:Body>
</s:Envelope>"""


def build_fe3_sync_updates_soap(
    cookie_encrypted_data: str,
    wu_category_id: str,
    cookie_expiration: str = "2030-01-01T00:00:00Z",
) -> str:
    created, expires, msg_id = _utc_window()
    return f"""<s:Envelope xmlns:a="http://www.w3.org/2005/08/addressing" xmlns:s="http://www.w3.org/2003/05/soap-envelope">
  <s:Header>
    <a:Action s:mustUnderstand="1">http://www.microsoft.com/SoftwareDistribution/Server/ClientWebService/SyncUpdates</a:Action>
    <a:MessageID>urn:uuid:{msg_id}</a:MessageID>
    <a:To s:mustUnderstand="1">{FE3_ENDPOINT}</a:To>
    <o:Security s:mustUnderstand="1" xmlns:o="http://docs.oasis-open.org/wss/2004/01/oasis-200401-wss-wssecurity-secext-1.0.xsd">
      <u:Timestamp u:Id="_0" xmlns:u="http://docs.oasis-open.org/wss/2004/01/oasis-200401-wss-wssecurity-utility-1.0.xsd">
        <u:Created>{created}</u:Created>
        <u:Expires>{expires}</u:Expires>
      </u:Timestamp>
      <wuws:WindowsUpdateTicketsToken wsu:id="ClientMSA" xmlns:wsu="http://docs.oasis-open.org/wss/2004/01/oasis-200401-wss-wssecurity-utility-1.0.xsd" xmlns:wuws="http://schemas.microsoft.com/msus/2014/10/WindowsUpdateAuthorization">
        <TicketType Name="MSA" Version="1.0" Policy="MBI_SSL"><user/></TicketType>
      </wuws:WindowsUpdateTicketsToken>
    </o:Security>
  </s:Header>
  <s:Body>
    <SyncUpdates xmlns="http://www.microsoft.com/SoftwareDistribution/Server/ClientWebService">
      <cookie>
        <Expiration>{cookie_expiration}</Expiration>
        <EncryptedData>{cookie_encrypted_data}</EncryptedData>
      </cookie>
      <parameters>
        <ExpressQuery>false</ExpressQuery>
        <InstalledNonLeafUpdateIDs>
          <int>1</int><int>2</int><int>3</int><int>11</int><int>19</int><int>2359974</int><int>5169044</int><int>8788830</int>
          <int>23110993</int><int>23110994</int><int>59830006</int><int>59830007</int><int>59830008</int><int>60484010</int>
          <int>62450018</int><int>62450019</int><int>62450020</int><int>98959022</int><int>98959023</int><int>98959024</int>
          <int>98959025</int><int>98959026</int><int>129905029</int><int>130040030</int><int>130040031</int><int>130040032</int>
          <int>130040033</int><int>138372035</int><int>138372036</int><int>139536037</int><int>158941041</int><int>158941042</int>
          <int>158941043</int><int>158941044</int>
        </InstalledNonLeafUpdateIDs>
        <OtherCachedUpdateIDs/>
        <SkipSoftwareSync>false</SkipSoftwareSync>
        <NeedTwoGroupOutOfSyncUpdates>true</NeedTwoGroupOutOfSyncUpdates>
        <FilterAppCategoryIds>
          <CategoryIdentifier><Id>{wu_category_id}</Id></CategoryIdentifier>
        </FilterAppCategoryIds>
        <TreatAppCategoryIdsAsInstalled>true</TreatAppCategoryIdsAsInstalled>
        <AlsoPerformRegularSync>false</AlsoPerformRegularSync>
        <ComputerSpec/>
        <ExtendedUpdateInfoParameters>
          <XmlUpdateFragmentTypes><XmlUpdateFragmentType>Extended</XmlUpdateFragmentType></XmlUpdateFragmentTypes>
          <Locales><string>en-US</string></Locales>
        </ExtendedUpdateInfoParameters>
        <ClientPreferredLanguages><string>en-US</string></ClientPreferredLanguages>
        <ProductsParameters>
          <SyncCurrentVersionOnly>false</SyncCurrentVersionOnly>
          <DeviceAttributes>{FE3_DEVICE_ATTRIBUTES}</DeviceAttributes>
          <CallerAttributes>E:Interactive=1&amp;IsSeeker=1&amp;Acquisition=1&amp;SheddingAware=1&amp;Id=Acquisition%3BMicrosoft.WindowsStore_8wekyb3d8bbwe&amp;</CallerAttributes>
          <Products/>
        </ProductsParameters>
      </parameters>
    </SyncUpdates>
  </s:Body>
</s:Envelope>"""


def build_fe3_extended_info_soap(
    cookie_encrypted_data: str,
    update_id: str,
    revision_number: str = "1",
) -> str:
    created, expires, msg_id = _utc_window()
    return f"""<s:Envelope xmlns:a="http://www.w3.org/2005/08/addressing" xmlns:s="http://www.w3.org/2003/05/soap-envelope">
  <s:Header>
    <a:Action s:mustUnderstand="1">http://www.microsoft.com/SoftwareDistribution/Server/ClientWebService/GetExtendedUpdateInfo2</a:Action>
    <a:MessageID>urn:uuid:{msg_id}</a:MessageID>
    <a:To s:mustUnderstand="1">{FE3_SECURED_ENDPOINT}</a:To>
    <o:Security s:mustUnderstand="1" xmlns:o="http://docs.oasis-open.org/wss/2004/01/oasis-200401-wss-wssecurity-secext-1.0.xsd">
      <u:Timestamp u:Id="_0" xmlns:u="http://docs.oasis-open.org/wss/2004/01/oasis-200401-wss-wssecurity-utility-1.0.xsd">
        <u:Created>{created}</u:Created>
        <u:Expires>{expires}</u:Expires>
      </u:Timestamp>
      <wuws:WindowsUpdateTicketsToken wsu:id="ClientMSA" xmlns:wsu="http://docs.oasis-open.org/wss/2004/01/oasis-200401-wss-wssecurity-utility-1.0.xsd" xmlns:wuws="http://schemas.microsoft.com/msus/2014/10/WindowsUpdateAuthorization">
        <TicketType Name="MSA" Version="1.0" Policy="MBI_SSL"><user/></TicketType>
      </wuws:WindowsUpdateTicketsToken>
    </o:Security>
  </s:Header>
  <s:Body>
    <GetExtendedUpdateInfo2 xmlns="http://www.microsoft.com/SoftwareDistribution/Server/ClientWebService">
      <updateIDs>
        <UpdateIdentity>
          <UpdateID>{update_id}</UpdateID>
          <RevisionNumber>{revision_number}</RevisionNumber>
        </UpdateIdentity>
      </updateIDs>
      <infoTypes>
        <XmlUpdateFragmentType>FileUrl</XmlUpdateFragmentType>
        <XmlUpdateFragmentType>FileDecryption</XmlUpdateFragmentType>
      </infoTypes>
      <deviceAttributes>{FE3_DEVICE_ATTRIBUTES}</deviceAttributes>
    </GetExtendedUpdateInfo2>
  </s:Body>
</s:Envelope>"""


def parse_fe3_sync_xml(sync_xml_text: str) -> List[Dict[str, str]]:
    """Decodes and extracts (file_name, update_id, revision_number) entries from FE3 SyncUpdates XML."""
    decoded = html.unescape(sync_xml_text)

    id_map: Dict[str, Tuple[str, str]] = {}
    for match in re.finditer(
        r'<UpdateInfo>.*?<ID>(\d+)</ID>.*?UpdateID="([0-9a-fA-F-]+)"\s+RevisionNumber="(\d+)"',
        decoded,
        flags=re.DOTALL,
    ):
        id_map[match.group(1)] = (match.group(2), match.group(3))

    entries: List[Dict[str, str]] = []
    for blk in re.finditer(r"<Update><ID>(\d+)</ID><Xml>(.*?)</Xml></Update>", decoded, flags=re.DOTALL):
        num_id, inner_xml = blk.group(1), blk.group(2)
        if num_id not in id_map:
            continue
        upd_id, rev = id_map[num_id]
        for fm in re.finditer(r'<File\b[^>]*FileName="([^"]+)"[^>]*>', inner_xml, flags=re.IGNORECASE):
            tag = fm.group(0)
            file_name = fm.group(1)
            mon_match = re.search(r'InstallerSpecificIdentifier="([^"]+)"', tag)
            resolved_name = file_name
            if mon_match and not file_name.startswith("Microsoft."):
                ext = Path(file_name).suffix
                if ext:
                    resolved_name = mon_match.group(1) + ext
            entries.append(
                {
                    "file_name": resolved_name,
                    "update_id": upd_id,
                    "revision_number": rev,
                }
            )
    return entries


def _parse_version_tuple(file_name: str) -> Tuple[int, ...]:
    match = re.search(r"_(\d+\.\d+\.\d+\.\d+)_", file_name)
    if not match:
        return (0, 0, 0, 0)
    return tuple(int(p) for p in match.group(1).split("."))


def _store_install_priority(file_name: str) -> Tuple[int, str]:
    if "VCLibs" in file_name:
        return (1, file_name)
    if "NET.Native.Framework" in file_name:
        return (2, file_name)
    if "NET.Native.Runtime" in file_name:
        return (3, file_name)
    if "UI.Xaml" in file_name:
        return (4, file_name)
    if "WindowsAppRuntime" in file_name:
        return (5, file_name)
    return (10, file_name)


def select_fe3_packages(entries: Sequence[Dict[str, str]], architecture: str = "x64") -> List[Dict[str, str]]:
    """Filters installable Appx/Msix packages for target arch, picks highest version, orders frameworks first."""
    arch = architecture.lower()
    best_by_key: Dict[str, Tuple[Tuple[int, ...], Dict[str, str]]] = {}

    for entry in entries:
        fn = entry.get("file_name", "")
        if not fn:
            continue
        fn_lower = fn.lower()
        if not re.search(r"\.(appx|appxbundle|msix|msixbundle)$", fn_lower):
            continue

        is_neutral = "_neutral_" in fn_lower
        is_target = f"_{arch}_" in fn_lower
        is_other = (
            "_x86_" in fn_lower
            or "_arm_" in fn_lower
            or (arch == "x64" and "_arm64_" in fn_lower)
            or (arch == "arm64" and "_x64_" in fn_lower)
        )
        if is_other and not is_neutral:
            continue
        if not is_neutral and not is_target and not fn_lower.endswith(("appxbundle", "msixbundle")):
            continue

        prefix = fn.split("_", 1)[0].lower()
        arch_tag = "neutral" if is_neutral else (arch if is_target else "bundle")
        key = f"{prefix}|{arch_tag}"
        ver = _parse_version_tuple(fn)

        if key not in best_by_key or ver > best_by_key[key][0]:
            best_by_key[key] = (ver, dict(entry))

    selected = [pair[1] for pair in best_by_key.values()]
    return sorted(selected, key=lambda e: _store_install_priority(e["file_name"]))


def _fe3_post(endpoint: str, soap_xml: str) -> str:
    raw = safe_http_request(
        endpoint,
        method="POST",
        body=soap_xml.encode("utf-8"),
        headers={"Content-Type": "application/soap+xml; charset=utf-8"},
        timeout=90,
    )
    return raw.decode("utf-8", errors="replace")


def install_store_product_via_fe3(
    product_id: str,
    architecture: str = "x64",
    work_dir: Path = Path("temp"),
    dry_run: bool = False,
) -> Dict[str, Any]:
    logger = get_logger()
    if dry_run:
        logger.log("DRYRUN", f"Would install ProductId '{product_id}' via Official Microsoft DisplayCatalog + FE3 SOAP API.")
        return {"success": True, "method": "FE3", "action": "DRYRUN", "installed_count": 0}

    stage_dir = Path(work_dir) / f"fe3-{product_id}"
    stage_dir.mkdir(parents=True, exist_ok=True)
    try:
        logger.log("INFO", f"Tier 2 (FE3): Querying DisplayCatalog WuCategoryId for ProductId '{product_id}'...")
        wu_cat_id = fetch_store_wu_category_id(product_id)

        logger.log("INFO", "Tier 2 (FE3): Requesting anonymous cookie from fe3.delivery.mp.microsoft.com...")
        cookie_xml = _fe3_post(FE3_ENDPOINT, build_fe3_get_cookie_soap())
        cookie_match = re.search(r"<EncryptedData>([^<]+)</EncryptedData>", cookie_xml)
        if not cookie_match:
            raise RuntimeError("FE3 GetCookie response did not include EncryptedData.")
        cookie_data = cookie_match.group(1)
        exp_match = re.search(r"<Expiration>([^<]+)</Expiration>", cookie_xml)
        cookie_exp = exp_match.group(1) if exp_match else "2030-01-01T00:00:00Z"

        logger.log("INFO", f"Tier 2 (FE3): Syncing updates for WuCategoryId '{wu_cat_id}'...")
        sync_xml = _fe3_post(FE3_ENDPOINT, build_fe3_sync_updates_soap(cookie_data, wu_cat_id, cookie_exp))
        packages = select_fe3_packages(parse_fe3_sync_xml(sync_xml), architecture=architecture)
        if not packages:
            raise RuntimeError(f"FE3 SyncUpdates returned no installable packages for '{product_id}'.")

        logger.log("INFO", f"Tier 2 (FE3): Resolved {len(packages)} official Microsoft package(s).")
        installed_count = 0

        for pkg in packages:
            ext_xml = _fe3_post(
                FE3_SECURED_ENDPOINT,
                build_fe3_extended_info_soap(cookie_data, pkg["update_id"], pkg["revision_number"]),
            )
            urls = [html.unescape(u) for u in re.findall(r"<Url>(https?://[^<]+)</Url>", ext_xml, flags=re.IGNORECASE)]
            download_url = next(
                (re.sub(r"^http://", "https://", u, flags=re.IGNORECASE) for u in urls if "delivery.mp.microsoft.com" in u.lower() or "windowsupdate.com" in u.lower()),
                None,
            )
            if not download_url:
                logger.log("WARN", f"Could not resolve CDN URL for '{pkg['file_name']}'; skipping.")
                continue

            local_file = stage_dir / pkg["file_name"]
            logger.log("INFO", f"Downloading {pkg['file_name']}...")
            safe_download_file(download_url, local_file)

            if not verify_microsoft_signature(local_file):
                raise ValueError(f"Security check failed: '{pkg['file_name']}' invalid Microsoft Authenticode signature.")

            if re.match(r"^Microsoft\.(WindowsStore|StorePurchaseApp|XboxIdentityProvider)", pkg["file_name"]):
                esc = str(local_file).replace("'", "''")
                run_powershell(f"Add-AppxProvisionedPackage -Online -PackagePath '{esc}' -SkipLicense -ErrorAction SilentlyContinue | Out-Null", timeout=240)

            install_appx_package_safe(local_file, require_ms_signature=True)
            installed_count += 1

        return {
            "success": installed_count > 0,
            "method": "FE3",
            "action": "INSTALLED" if installed_count > 0 else "FAILED",
            "installed_count": installed_count,
        }
    finally:
        shutil.rmtree(stage_dir, ignore_errors=True)


def install_microsoft_store(
    architecture: str = "x64",
    work_dir: Path = Path("temp"),
    wsreset_timeout: int = 180,
    dry_run: bool = False,
    force: bool = False,
) -> Dict[str, Any]:
    logger = get_logger()
    status = get_store_status()

    if status.get("store_installed") and not force:
        logger.log("OK", f"Microsoft Store is already installed ({status.get('store_version')}).")
        return {"success": True, "action": "SKIPPED", "method": "Existing", "version": status.get("store_version")}

    if dry_run:
        logger.log("DRYRUN", "Would install Microsoft Store via Tier 1 (wsreset -i) with automatic Tier 2 FE3 SOAP fallback.")
        return {"success": True, "action": "DRYRUN", "method": "wsreset+FE3", "version": None}

    tier1 = invoke_wsreset_install(timeout_seconds=wsreset_timeout)
    if tier1.get("success"):
        return {"success": True, "action": "INSTALLED", "method": "wsreset", "version": tier1.get("version")}

    logger.log("WARN", f"Tier 1 (wsreset -i) did not complete ({tier1.get('error')}). Engaging Tier 2 (FE3 Fallback)...")
    tier2 = install_store_product_via_fe3(STORE_PRODUCT_ID, architecture=architecture, work_dir=work_dir)
    if tier2.get("success"):
        post = get_store_status()
        logger.log("OK", f"Microsoft Store installed via official FE3 fallback ({post.get('store_version')}).")
        return {"success": True, "action": "INSTALLED", "method": "FE3", "version": post.get("store_version")}

    return {"success": False, "action": "FAILED", "method": "wsreset+FE3", "version": None}
