# Start a private preview

## One-time source setup

Use a dedicated OCI DevOps project with a hosted code repository and no existing project log. You need permission to push to that repository. No GitHub token, Docker installation or local image push is needed. The OCI DevOps repository is an external input. Resource Manager does not create Git credentials.

Download [the six build files](dist/oci-devops-source.zip). With your normal OCI Git authentication configured, clone the dedicated repository using its HTTPS clone URL. Keep credentials out of the URL. In a clean checkout of its default branch, review the six files before pushing.

```sh
git clone "$OCI_REPOSITORY_URL" renderer-source
cd renderer-source
unzip ../oci-devops-source.zip
git add build_spec.yaml function/Dockerfile function/requirements.txt function/func.py function/presentation.py function/email.html
git diff --cached --stat
git commit -m "Add the alert renderer build"
git push origin HEAD
git rev-parse HEAD
```

Record the full SHA and repository OCID. A repository may already contain an initial commit even if the Console reports no commits. Cloning preserves that history.

## Launch the stack

1. Open the Deploy button in the README. Check the URL, review Oracle's terms and select a dedicated compartment. For a pinned release, download the ZIP from the reviewed commit instead.
2. Select the same region and compartment as the source, a unique name, GENERIC_X86 and an appropriate subnet. Set the repository OCID and full SHA. Leave the image blank. Check [IAM](orm/IAM.md). Use a new application or an isolated compatible application.
3. Keep preview on and the alarm and schedule off. Review Plan before Apply. The managed runner builds the image and checks the handler. Resource Manager waits for OCIR delivery and pins the Function digest. Check the build log and subscription state.
4. To test alerts, select a dedicated metric namespace, enable the alarm and generate a matching event. Inspect preview/ in the private bucket. Never treat a preview as email delivery. For real delivery, verify the approved sender, recipient and email policy before disabling preview.
5. The [optional detection examples](detections/README.md) require mapping to your own Audit data. No live security detections are enabled by default.

Use a separate project for another independent stack because the project log is shared at the project level. Keep the source repository and project outside stack teardown. Review bucket retention before destruction.

## Enable the continuous demo

Follow the [Audit and Log Analytics walkthrough](docs/continuous.md) after preview. It includes the saved search, connector filter, schedule variables, verification and teardown. Real events can reveal the actor and source IP. Restrict the mailbox and log group before enabling delivery.
