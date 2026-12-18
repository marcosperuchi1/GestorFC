"""Promote only the exact, already verified 18.395 Windows artifact.

No source rebuild, no re-signing, no downgrade. Verify the candidate provenance,
archive and executable checksums, every required test report, and the existing
Minisign signature before exposing the version through the production feed.
"""
from __future__ import annotations
import base64, hashlib, json, os, re, shutil, subprocess, sys, time, urllib.error, urllib.parse, urllib.request, zipfile
from pathlib import Path

REPO = "marcosperuchi1/GestorFC"
RUN_ID = 50299342955
JOB_ID = 155149102803
COMMIT = "55d3af830b025100b5c1e49c3de11f6f60214f49"
ARTIFACT_ID = 17229383967
ARTIFACT_NAME = "FutBR-18.395-Player-Loans-Test-50299342955"
ARCHIVE_SHA = "3c4baf5c4ad3600c63d970268c9a313d81d1c9b39e1e144190d1e6e9e740c806"
BRANCH = "feature/desktop-18395-player-loans"
VERSION = "18.395.0"
MIN_PREDECESSOR = (18,393,0)
TARGET = (18,395,0)
CANDIDATE_EXE = "FutBR-Manager-18.395-Teste-Windows.exe"
EXE = "FutBR-Manager-18.395-Windows.exe"
BASE = "https://download.futbrmanager.com.br/updates/"
FEED = BASE + "latest.json"
SHA_FILE = "SHA256SUMS-18395.txt"
REPORT = "public-updater-18395-tests.json"

def require(ok, message):
    if not ok:
        raise RuntimeError(message)

def sha_file(path):
    h=hashlib.sha256()
    with Path(path).open("rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""):h.update(b)
    return h.hexdigest()

def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))

def write_json(path,data):
    Path(path).write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")

def gh_json(path):
    return json.loads(subprocess.check_output(["gh","api",path],timeout=60))

def file_one(root,name):
    matches=[p for p in root.rglob(name) if p.is_file()]
    require(len(matches)==1,"Expected exactly one candidate file: "+name)
    return matches[0]

def verify_candidate_reports(root):
    final=read_json(file_one(root,"candidate-validation-18395-tests.json"))
    require(final.get("version")==VERSION and all(final.get(x) is True for x in
        ("ok","sameUpdaterIdentity","onlyObsoletePreviewScriptRemoved","executableInventoryVerified")),
        "Final candidate validation missing")
    require(final.get("executableScripts")==128,"Final script audit count mismatch")
    digest=final.get("sourceSha256")
    require(isinstance(digest,str) and re.fullmatch(r"[0-9a-f]{64}",digest),"Invalid final source hash")
    gates={
      "player-loans-18395-tests.json": (VERSION,("ok","originalEngineExecuted","salarySplitExact","packedLoanData","noDuplicateOrLostPlayer","automaticReturnAndDismissedManager","offerAcceptReject","borrowFromAI","mainGameScriptSyntax")),
      "player-loans-ui-18395-tests.json": (VERSION,("ok","originalClickDispatch","listingAcceptance","borrowing","activeManagerRendered")),
      "career-start-preview-18394-tests.json": ("18.394.0",("ok","actualGameSource","originalClickAndChangeHandlers","clickClubToNationalImmediate","changedNationalFlagAndName","emptySelectionClearsCard","switchBackRestoresClub","freePlanStillCannotStartNational")),
    }
    for name,(version,fields) in gates.items():
        r=read_json(file_one(root,name))
        require(r.get("version")==version and r.get("sourceSha256")==digest and all(r.get(k) is True for k in fields),
                "Missing final-source test: "+name)
    r=read_json(file_one(root,"desktop-version-18395-install.json"))
    require(r.get("version")==VERSION and all(r.get(k) is True for k in
        ("ok","signedUpdaterTrustPreserved","updaterEndpointUnchanged","nativeAppIdentityUnchanged")),"Updater trust gate missing")
    return digest

def prepare(root):
    root.mkdir(parents=True,exist_ok=True)
    run=gh_json(f"repos/{REPO}/actions/runs/{RUN_ID}")
    require(run.get("id")==RUN_ID and run.get("head_sha")==COMMIT and run.get("head_branch")==BRANCH
            and run.get("status")=="completed" and run.get("conclusion")=="success"
            and run.get("path","").split("@")[0]==".github/workflows/build-desktop-candidate-18395.yml",
            "Candidate run is not the exact successful build")
    job=gh_json(f"repos/{REPO}/actions/jobs/{JOB_ID}")
    require(job.get("id")==JOB_ID and job.get("run_id")==RUN_ID and job.get("conclusion")=="success",
            "Candidate job is not the exact successful job")
    steps={s["name"]:s.get("conclusion") for s in job.get("steps",[])}
    required=("Build 18.395 candidate with player loans","Verify real career start mode and identity card after final version bump",
              "Verify 225343-player sync and lossless 452-shard save switching","Verify 2043 rollover and realistic AI squad distribution",
              "Prepare all inherited validation scripts","Verify actual signed Windows candidate without publishing",
              "Upload verified test build (no production feed changes)")
    require(all(steps.get(k)=="success" for k in required) and all(s.get("conclusion")!="failure" for s in job.get("steps",[])),
            "Candidate mandatory CI steps incomplete")
    artifact=gh_json(f"repos/{REPO}/actions/artifacts/{ARTIFACT_ID}")
    require(artifact.get("id")==ARTIFACT_ID and artifact.get("name")==ARTIFACT_NAME
            and artifact.get("expired") is False and artifact.get("digest")=="sha256:"+ARCHIVE_SHA
            and artifact.get("workflow_run",{}).get("id")==RUN_ID
            and artifact.get("workflow_run",{}).get("head_sha")==COMMIT,"Wrong or expired candidate artifact")
    archive=root/"candidate.zip"
    with archive.open("wb") as f:
        subprocess.run(["gh","api",f"repos/{REPO}/actions/artifacts/{ARTIFACT_ID}/zip"],stdout=f,check=True,timeout=180)
    require(sha_file(archive)==ARCHIVE_SHA,"Downloaded archive differs from GitHub's verified artifact digest")
    extracted=root/"candidate"
    extracted.mkdir(exist_ok=False)
    with zipfile.ZipFile(archive) as z:
        members=z.infolist()
        require(len(members)<100 and sum(m.file_size for m in members)<220_000_000,"Unexpected candidate archive contents")
        for m in members:
            p=(extracted/m.filename).resolve()
            require(p.is_relative_to(extracted.resolve()) and not (m.external_attr>>16)&0o170000==0o120000,"Unsafe archive member")
        z.extractall(extracted)
    digest=verify_candidate_reports(extracted)
    exe=file_one(extracted,CANDIDATE_EXE)
    signature=file_one(extracted,CANDIDATE_EXE+".sig")
    expected=file_one(extracted,SHA_FILE).read_text(encoding="utf-8-sig").strip()
    m=re.fullmatch(r"([0-9a-fA-F]{64})\s+"+re.escape(CANDIDATE_EXE),expected)
    require(m is not None,"Invalid candidate checksum record")
    size=exe.stat().st_size
    require(40_000_000<=size<=200_000_000 and sha_file(exe)==m[1].lower(),"Candidate executable size or digest mismatch")
    with exe.open("rb") as f:require(f.read(2)==b"MZ","Candidate is not an EXE")
    sig=signature.read_text(encoding="utf-8-sig").strip()
    require(32<=len(sig)<=16384 and bool(base64.b64decode(sig,validate=True)),"Bad updater signature encoding")
    out=root/"release"
    out.mkdir(exist_ok=False)
    shutil.copyfile(exe,out/EXE)
    (out/(EXE+".sig")).write_text(sig+"\n",encoding="utf-8")
    manifest={"version":VERSION,"notes":"18.395: empréstimos de jogadores, divisão salarial, propostas, retorno automático e correção da escolha inicial entre clube e seleção.",
              "platforms":{"windows-x86_64":{"signature":sig,"url":BASE+EXE}}}
    write_json(out/"latest.json",manifest)
    (out/"SHA256SUMS.txt").write_text(m[1].lower()+"  "+EXE+"\n",encoding="ascii")
    receipt={"ok":True,"version":VERSION,"candidateRun":RUN_ID,"candidateCommit":COMMIT,"artifactId":ARTIFACT_ID,
             "artifactSha256":ARCHIVE_SHA,"sourceSha256":digest,"installerSha256":m[1].lower(),"installerBytes":size,
             "candidateAllMandatoryChecksPassed":True,"signedCandidateArchiveExact":True}
    write_json(out/"candidate-provenance-18395.json",receipt)
    print(json.dumps(receipt),flush=True)

def version_of(data):
    v=json.loads(data).get("version")
    require(isinstance(v,str) and re.fullmatch(r"\d+\.\d+\.\d+",v),"Invalid updater version")
    return tuple(map(int,v.split(".")))

def official(url):
    p=urllib.parse.urlsplit(url)
    require(p.scheme=="https" and p.hostname=="download.futbrmanager.com.br" and p.port in (None,443)
            and p.username is None and p.password is None and not p.query and not p.fragment
            and p.path.startswith("/updates/"),"Unexpected update origin")
    return p.path

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):
        raise RuntimeError("Unexpected updater redirect")

def public_open(url):
    path=official(url)
    q=urllib.request.Request(url,headers={"User-Agent":"FutBR-Verified-Release-Promotion/18.395",
        "Cache-Control":"no-cache","Accept-Encoding":"identity"})
    r=urllib.request.build_opener(NoRedirect()).open(q,timeout=35)
    require(official(r.geturl())==path and r.status==200,"Unexpected public update response")
    require(r.headers.get("Content-Encoding","identity").lower() in ("","identity"),"Unexpected encoded update response")
    return r

def small_public(url,limit=131072):
    with public_open(url) as r:
        data=r.read(limit+1)
        require(len(data)<=limit,"Oversized updater metadata")
        return data

def digest_stream(stream):
    h=hashlib.sha256();size=0
    for b in iter(lambda:stream.read(1024*1024),b""):
        size+=len(b);require(size<=200_000_000,"Oversized installer")
        h.update(b)
    return h.hexdigest(),size

def retry(fn,seconds=240):
    deadline=time.monotonic()+seconds;attempt=0
    while True:
        attempt+=1
        try:return fn()
        except (urllib.error.HTTPError,urllib.error.URLError,TimeoutError,ConnectionError) as e:
            if isinstance(e,urllib.error.HTTPError) and e.code not in (404,429,500,502,503,504):raise
            if time.monotonic()>=deadline:raise
            print("Public CDN waiting, attempt",attempt,type(e).__name__,flush=True)
            time.sleep(8)

def verify_distribution(out,manifest_bytes,expected,size,require_feed):
    sig=(out/(EXE+".sig")).read_bytes()
    require(retry(lambda:small_public(BASE+EXE+".sig",16384))==sig,"Public signature bytes differ")
    def download():
        with public_open(BASE+EXE) as r:
            return digest_stream(r)
    require(retry(download)==(expected,size),"Public installer bytes differ")
    if require_feed:
        deadline=time.monotonic()+240
        while True:
            data=retry(lambda:small_public(FEED),seconds=70)
            v=version_of(data)
            require(v<=TARGET,"A newer public updater version was published")
            if data==manifest_bytes:break
            if v==TARGET:raise RuntimeError("Public version has a different manifest")
            require(time.monotonic()<deadline,"CDN did not expose new latest.json")
            time.sleep(8)

def publish(root,key):
    out=root/"release";receipt=read_json(out/"candidate-provenance-18395.json")
    require(receipt.get("ok") is True and receipt.get("candidateCommit")==COMMIT and receipt.get("artifactSha256")==ARCHIVE_SHA,"Missing candidate provenance")
    exe=out/EXE;sig=out/(EXE+".sig");expected=receipt["installerSha256"];size=receipt["installerBytes"]
    require(sha_file(exe)==expected and exe.stat().st_size==size,"Prepared executable changed")
    # Reverify using the key derived from the ORIGINAL configured production signer.
    subprocess.run(["cargo","run","--release","--quiet","--manifest-path",".github/tools/derive_tauri_pubkey/Cargo.toml",
                    "--","verify",str(key),str(exe),str(sig)],check=True,timeout=180)
    manifest_bytes=(out/"latest.json").read_bytes()
    manifest=json.loads(manifest_bytes)
    require(manifest.get("version")==VERSION and manifest.get("platforms")=={"windows-x86_64":{"url":BASE+EXE,"signature":sig.read_text().strip()}},"Invalid prepared manifest")
    public_before=version_of(retry(lambda:small_public(FEED)))
    require(MIN_PREDECESSOR<=public_before<=TARGET,"Public version is not an approved predecessor or target")
    creds={k:os.environ.get(k,"").strip() for k in ("R2_ACCOUNT_ID","R2_BUCKET","R2_ACCESS_KEY_ID","R2_SECRET_ACCESS_KEY")}
    require(all(creds.values()),"Original production R2 credentials unavailable")
    import boto3
    from botocore.exceptions import ClientError
    client=boto3.client("s3",region_name="auto",
        endpoint_url="https://"+creds["R2_ACCOUNT_ID"]+".r2.cloudflarestorage.com",
        aws_access_key_id=creds["R2_ACCESS_KEY_ID"],aws_secret_access_key=creds["R2_SECRET_ACCESS_KEY"])
    bucket=creds["R2_BUCKET"]
    def get_origin_feed():
        r=client.get_object(Bucket=bucket,Key="updates/latest.json")
        body=r["Body"]
        try:data=body.read(131073)
        finally:body.close()
        require(len(data)<=131072,"Oversized origin metadata")
        return data,r.get("ETag")
    before,etag=get_origin_feed();origin_version=version_of(before)
    require(MIN_PREDECESSOR<=origin_version<=TARGET and public_before<=origin_version,"Origin/public version disagreement or downgrade refused")
    print(json.dumps({"publicBefore":".".join(map(str,public_before)),"originBefore":".".join(map(str,origin_version)),"target":VERSION}),flush=True)
    if origin_version==TARGET:
        require(before==manifest_bytes,"Version 18.395 already exists with different metadata; refusing overwrite")
    # Versioned file names are immutable. Existing identical objects are reused.
    for path in (exe,sig):
        keyname="updates/"+path.name
        try:r=client.get_object(Bucket=bucket,Key=keyname)
        except ClientError as e:
            if str(e.response.get("Error",{}).get("Code")) not in ("NoSuchKey","404","NotFound"):raise
            require(origin_version<TARGET,"Published version references missing origin asset")
            client.upload_file(str(path),bucket,keyname,ExtraArgs={"ContentType":"application/octet-stream",
                "CacheControl":"public, max-age=31536000, immutable"})
            r=client.get_object(Bucket=bucket,Key=keyname)
        stream=r["Body"]
        try:actual=digest_stream(stream)
        finally:stream.close()
        require(actual==(sha_file(path),path.stat().st_size),"Immutable R2 object differs: "+path.name)
    # Do not expose the mutable latest.json until the full public installer and .sig
    # have been downloaded and checked, so no player can see a broken release.
    verify_distribution(out,manifest_bytes,expected,size,False)
    current,current_etag=get_origin_feed()
    require(current==before and current_etag==etag,"Origin feed changed during promotion; refusing overwrite")
    if origin_version<TARGET:
        client.put_object(Bucket=bucket,Key="updates/latest.json",Body=manifest_bytes,
            ContentType="application/json; charset=utf-8",CacheControl="public, max-age=60")
    # Verify public metadata and download again after the feed switch.
    verify_distribution(out,manifest_bytes,expected,size,True)
    result={**receipt,"publicBefore":".".join(map(str,public_before)),"publicVersionVerified":VERSION,
        "feed":FEED,"installer":BASE+EXE,"originalMinisignSignatureVerified":True,
        "immutableAssetBytesVerified":True,"publicInstallerDownloadSha256Verified":True,
        "manifestPublishedLast":True,"publicManifestExact":True,"alreadyPublishedIdentically":origin_version==TARGET}
    write_json(out/REPORT,result)
    print(json.dumps(result,ensure_ascii=False),flush=True)

if __name__=="__main__":
    mode,root=sys.argv[1:3]
    if mode=="prepare":prepare(Path(root).resolve())
    elif mode=="publish":publish(Path(root).resolve(),Path(sys.argv[3]).resolve())
    else:raise SystemExit("usage: promote_verified_artifact_18_395.py prepare|publish <workdir> [key]")
