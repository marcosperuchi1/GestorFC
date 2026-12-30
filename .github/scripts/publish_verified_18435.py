"""Publish signed installer only from the same fully validated Windows run."""
from __future__ import annotations
import base64, hashlib, json, os, re, shutil, subprocess, sys, time, urllib.error, urllib.parse, urllib.request, zipfile
from pathlib import Path

VERSION = "18.435.0"
# Desktop release numbering is major.sequential_build.0. Derive the
# comparison tuples from the single release identity, never copy stale tuples.
TARGET = tuple(int(part) for part in VERSION.split("."))
if len(TARGET) != 3 or TARGET[1] < 1 or TARGET[2] != 0:
    raise RuntimeError("Unsupported desktop release version: " + VERSION)
# 18.435 cannot deploy until 18.434 is publicly verified.
MIN_PREDECESSOR = (18, 434, 0)
EXE = "FutBR-Manager-18.435-Windows.exe"
BASE = "https://download.futbrmanager.com.br/updates/"
FEED = BASE + "latest.json"
REPORT = "public-updater-18435-tests.json"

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

def verify_candidate_reports(root):
    final=read_json(root/"candidate-validation-18435-tests.json")
    require(final.get("version")==VERSION and all(final.get(x) is True for x in
        ("ok","sameUpdaterIdentity","onlyObsoletePreviewScriptRemoved","executableInventoryVerified","loanOfferRoundPopupVerified","competitionPyramidVerified","clubVisualAndLoanVacationVerified","clubIdentityAuditVerified","clubUpdateVerified","argentinaTournamentsVerified","southAmericaFormatsVerified","splitCupBracketVerified","colombiaTournamentsVerified","rioPlataLeaguesVerified","andeanLeaguesVerified","enlargedNativeIconSourceVerified","boliviaChileVerified","mexicoCostaRicaVerified","missingClubsVerified","europeStandingsVerified","groupProgressVerified","portugalTurkeyVerified","northwestEuropeVerified","clubRostersCrestsVerified","badgesWorldCupVerified","syncRecoveryVerified","diskFirstReturnVerified","permanentSaleOffersVerified","actualDiskReturnVerified","playerRosterUpdatesVerified","manualTransfersVerified","rosterPersistenceVerified","uniformLateralsVerified","runtimeOptimizationVerified","runtimeVisual18422Verified","runtimeGallery18423Verified","trophyGallery18424Verified","splitTitleHistory18425Verified","balancedRankingGallery18426Verified","lowerDivisionTrophyGallery18427Verified","supercups18428Verified","honorsNamesCups18429Verified","saleInboxInfra18430Verified","matchCenterFastSaves18431Verified","tacticsBoundedIO18432Verified","historyScrollFastCodec18433Verified","premiumWelcome18434Verified","fastCareerIO18435Verified")),
        "Final candidate validation missing")
    require(final.get("executableScripts")==128,"Final script audit count mismatch")
    digest=final.get("sourceSha256")
    source=(root/"src/index.html").read_text(encoding="utf8")
    require(hashlib.sha256(source.encode("utf8")).hexdigest()==digest,"Final packaged HTML changed")
    gates={
      "fast-career-io-18435-tests.json": (VERSION,('ok', 'sameHashBytes', 'rejectsNonJsonReuse', 'legacyFallback', 'fullPackedPlayerRoundTrip', 'samePropertyOrder', 'archiveDeltaReusesOnlySameCareer', 'restoredWorkingKeysIndependent', 'missingPriorFallsBack', 'missingSourceRollsBack', 'failedManifestPreservesPrior', 'boundedKnownCopy', 'unchangedHistories', 'reducedArchiveWrites')),
      "premium-welcome-18434-tests.json": ("18.434.0",('ok', 'visibleForFreeOnly', 'correctPrice', 'allFourBenefits', 'purchaseUsesOfficialSite', 'secureNativePurchase', 'noClientPlanGrant', 'verifiedLicenseUnlocks', 'pendingAndDeniedStayFree', 'expiredAndSwitchedAccountsProtected', 'noDuplicateOffers', 'preservesCareerControls', 'compactWindowScroll', 'localizedOffer')),
      "history-scroll-fast-codec-18433-tests.json": ("18.433.0",('ok', 'careerHeaderFixed', 'allCareerYearsReachable', 'scrollPositionRetained', 'unemployedNoticeFits', 'compactWindowReachable', 'otherHistoriesReachable', 'standaloneTableReachable', 'nativeCodecExercised', 'codecBytesIdentical', 'legacyCodecCompatible', 'invalidBase64Rejected', 'compressedPlayersIdentical', 'mixedPlayerFieldsPreserved')),
      "tactics-bounded-io-18432-tests.json": ("18.432.0",('ok', 'fullWidthBench', 'sameCardColumns', 'readOnlyPreserved', 'allReserveCardsReachable', 'compressedWriteGroups', 'storedBytesBounded', 'exactHashReuse', 'workerReadGroups', 'noConcurrentBatches', 'legacyReadCompatible', 'oversizeAlone', 'missingShardRejected', 'atomicFailureRecovery', 'completeCareerRoundTrip', 'nativeBridgeValidated')),
      "match-center-fast-saves-18431-tests.json": ("18.431.0",('ok', 'argentineCupCorrect', 'brazilCupCorrect', 'leagueCupCorrect', 'continentalCorrect', 'nationalCorrect', 'splitLeagueCorrect', 'neutralScores', 'incrementalDOM', 'fullWidthResponsive', 'matchControlsPreserved', 'canonicalWorkerUiReuse', 'identicalHistoryRestored', 'changedHistoryPersisted', 'legacyReaderCompatible', 'previousSavePreservedOnFailure', 'boundedSingleFlight', 'unknownLargeCollectionSharded', 'serializedPlayerOnce')),
      "sale-inbox-infra-18430-tests.json": ("18.430.0",('ok', 'fullScreenDesktop', 'fullScreenSmallWindow', 'acceptKeepsOpen', 'rejectKeepsOpen', 'emptyKeepsOpen', 'explicitClose', 'scopePreserved', 'staleBuyerPruned', 'samePlayerOtherOffersRemoved', 'otherPlayersPreserved', 'financialLedger', 'noDebt', 'userControl', 'inactiveExcluded', 'maxLevelFive', 'oncePerSeason', 'noPlayerScan', 'existingLevelsPreserved', 'savedLevelsPreserved', 'nativeEngineHook', 'boundedClubPass')),
      "honors-names-cups-18429-tests.json": ("18.429.0",('ok', 'organizedHonors', 'nameMigration', 'baseDecoder', 'idsAndStatsPreserved', 'threeCups', 'nativeCalendar', 'nativeMatches', 'scottishPenaltyBonus', 'eflTwoLegSemifinals', 'portugalEightClubs', 'noDoubleBooking', 'newSeasonsOnly', 'rankBalanced')),
      "supercups-18428-tests.json": ("18.428.0",('ok', 'tenCompetitions', 'firstSeasonPreserved', 'qualifiedFromPriorResults', 'doubleWinnerRules', 'fourTeamRules', 'noInventedQualifiers', 'sharedDates', 'noDoubleBookings', 'correctSemifinalWinners', 'uniqueFixtures', 'savedStagesPreserved', 'actualNativeMatchEngine', 'actualNativeCalendar', 'rankWeights', 'allTenTrophyIds', 'previousCalendarUnchanged')),
      "trophy-gallery-18427-tests.json": ("18.427.0",('ok', 'exactCompetitionArt', 'allNewAssetsDecoded', 'distinctTransparentAssets', 'discreetArtworkNotice', 'previousTrophiesPreserved', 'lowerDivisionArtDistinct', 'leagueCupsDistinct', 'reservedExactIdentifiers', 'unmappedCompetitionPreserved', 'visualOnly')),
      "balanced-ranking-18426-tests.json": ("18.426.0",('ok', 'oneLeagueBudget', 'splitWinnersBalanced', 'partialSeasonWeighted', 'historicalSeasonsPreserved', 'independentCupNotLeague', 'threeRankingPathsAgree', 'fractionalColumn', 'archiveAndGalleryPreserved', 'performanceUnchanged', 'fourYearWindow', 'ambiguousClaimsNotDoubleCredited')),
      "trophy-gallery-18426-tests.json": ("18.426.0",('ok', 'exactCompetitionArt', 'allNewAssetsDecoded', 'distinctTransparentAssets', 'discreetArtworkNotice', 'previousTrophiesPreserved', 'splitLeagueAliases', 'worldAndNationalTrophiesDistinct', 'assetRendererOnly')),
      "split-title-history-18425-tests.json": ("18.425.0",('ok', 'correctArgentinaThreeTitles', 'phaseLabelsDistinct', 'noFalseAnnualTitles', 'legacyAnnualPreserved', 'realFinalsPreserved', 'singleEditionDedup', 'allSourcesConsistent', 'coachAuditAndBonusCorrected', 'existingArchivesUntouched', 'playerHonorsCorrected', 'authoritativeWinnerPreserved', 'unfinishedFinalNotAwarded')),
      "trophy-gallery-18424-tests.json": ("18.424.0",('ok', 'exactCompetitionArt', 'allNewAssetsDecoded', 'distinctTransparentAssets', 'discreetArtworkNotice', 'previousTrophiesPreserved', 'splitLeagueAliases', 'worldAndNationalTrophiesDistinct', 'visualOnly')),
      "runtime-gallery-18423-tests.json": ("18.423.0",('ok', 'fewerNativeRequests', 'boundedNonPlayerWrites', 'playersStillIsolated', 'noParallelTransactions', 'sameShardBoundaries', 'failedGroupedWritePreserved', 'completeHistoryRoundTrip', 'offlineTrophies', 'hiddenCreditsAccessible', 'recopaMundialPreserved', 'nationalTabAndTitleHistoryPreserved', 'splitSeasonArtAliases')),
      "runtime-visual-18422-tests.json": ("18.422.0",('ok', 'sameSquareDragCard', 'originalDragSourceUnchanged', 'previewCleanup', 'offlineTrophyImagesDecoded', 'trophyCreditsAndExistingImagesPreserved', 'boundedCooperativeYield', 'fallbackYieldTested')),
      "runtime-optimization-18421-tests.json": ("18.421.0",("ok","identicalChunkBoundariesAndHashes","allHistoryAndPlayerFieldsPreserved","unchangedShardsReused","previousDataSurvivesFailure","packedOncePerChangedPlayer","packedDecodeEquivalent","paletteChangesNeverStale","paletteResultIsolated","palettePriorityPreserved","exactOptimizationInventoryVerified")),
      "laterals-18420-tests.json": ("18.420.0",('ok', 'legacyAliases', 'bothSidesFullFit', 'sameRoleQuality', 'formationGeometry', 'manualDrag', 'automaticLineup', 'generatedPlayers', 'oldSaveMigration', 'compactRosterDecoder', 'profileDisplay', 'manualTransfer', 'importedTransfer', 'otherPositionsPreserved')),
      "roster-persistence-18420-tests.json": ("18.420.0",('ok', 'legacyMigrationPreservesOverrides', 'newestCompleteTransactionWins', 'undoDoesNotResurrect', 'oldEditorFallbackPreserved', 'invalidBundleRejected', 'premiumUpdateAndManual', 'authorOnlyImportAndTemplate', 'freeBlocked', 'legacyIndexedDBMigratedToNative', 'versionChangePreservedRoster', 'packagedBaseCannotOverride', 'nativeCheckpointFailurePreserved', 'nativeUndoAndReload')),
      "manual-transfers-18419-tests.json": ("18.419.0",('ok', 'atomicTwoClubPlan', 'attributesPreserved', 'duplicateAndStaleSelectionRejected', 'licenseRequired', 'datedManualProtection', 'incrementalMovement', 'incrementalIdempotent', 'unknownIdentityNotAdded', 'actualManualButton', 'actualManualIndexedDB', 'actualManualReload', 'actualManualUndo', 'actualImportFile')),
      "player-roster-updates-18418-tests.json": ("18.418.0",('ok', 'mixedColumnLayouts', 'partialPositiveEvidence', 'alternateLanguageRoster', 'numberedCareerMembership', 'datedWikidataMembership', 'conflictsAndPastFutureBlocked', 'nationalityFallback', 'crossLanguageIdentity', 'legacyTransferNoDuplicate', 'sameBirthdayDistinctPlayers', 'existingAttributesPreserved', 'coachIndependent', 'verifiedDeparture', 'absenceNeverDeletes', 'idempotent', 'actualPlayerButton', 'actualPlayerIndexedDB', 'newCareerOverrideObserved', 'actualPlayerReload', 'actualPlayerUndo')),
      'disk-first-return-18417-tests.json': ("18.417.0",('ok', 'allFieldsAndHistoryPreserved', 'metadataOnlyReturn', 'boundedWrites', 'atomicPreviousCheckpoint', 'actualArchiveDecoder', 'previousSavePreservedOnIoFailure', 'hashReuse', 'workerGraphReleased')),
      'permanent-sale-offers-18417-tests.json': ("18.417.0",('ok', 'eligibleBuyerOffers', 'noForcedSale', 'duplicatePrevention', 'vacationPause', 'disabledNotificationsDoNotPause', 'seenOffersDoNotPause', 'insolventOffersRemoved', 'noOffersFromBrokeClubs', 'unlistingRemovesOffers', 'inboxRetainedUntilRendered', 'salePopupNotDuplicated', 'oldCareerInboxDiscarded')),
      'disk-first-long-career-18417-tests.json': ("18.417.0",('ok', 'actualWorkerDiskReturn', 'metadataOnly', 'namedCareersAndHistoryPreserved', 'withinMeasuredMemoryBudget', 'automaticSaleVacationDialog', 'twoActualManualVacationStops')),
      "sync-recovery-18416-tests.json": ("18.416.0",('ok', 'allFieldsAndHistoryPreserved', 'watchdogRecovered', 'lastSaveUntouched', 'previousSameCareerOnly', 'destructiveRetryBlocked', 'noWorkerCloneOnRecovery', 'invalidBatchRejected', 'completeStreamVerified', 'partialStateDiscarded')),
      "badges-world-cup-18415-tests.json": ("18.415.0",('ok', 'all24OfflineBadges', 'manualCrestsPreserved', 'officialCrestsPreserved', 'fictionalBadgesIdentified', 'allBadgesTransparent', 'worldCup32MatchView', 'worldCupThirdPlaceVisible', 'worldCupNoClipping', 'adaptiveCardSizes', 'resizeAndZoomVerified', 'officialBracketLinksPreserved', 'rosterAndClubIdsUnchanged')),
      "club-rosters-crests-18414-tests.json": ("18.414.0",('ok', 'desktopAndWorkerRosters', 'realPlayersInCareer', 'all20Playable', 'noDuplicateNewIdentities', 'donorTransfersPreserved', 'all20Palettes', 'allRecoveredCrestsTransparent', 'manualOverridesPreserved', 'binaryAndClubIdsUnchanged', 'sourceProvenance', 'noFabricatedNationality','prebuiltRoleDepth','simulatedSupportIdentified')),
      "northwest-europe-18413-tests.json": ("18.413.0",('ok', 'memberships', 'calendar2026And2027', 'scottishSplit38', 'scottishChampionship36', 'splitRankLocked', 'dutchPeriodsAndReserveExclusion', 'belgianPromotionPlayoff', 'scottishPromotionPlayoff', 'dutchPromotionPlayoff', 'balancedMovement', 'noDuplicateFixtures', 'packedSave', 'legacyRulesPreserved', 'newClubIdentityPreserved', 'realMatchEngine', 'newLeagueTabsAndStandings')),
      "portugal-turkey-18412-tests.json": ("18.412.0",('ok', 'portugal18x18', 'turkey18x20', 'portugueseReserveExcluded', 'portuguesePlayoffHomeAway', 'portuguesePromotionAndRetention', 'turkishTopFivePlayoff', 'turkishHigherSeedSecondLeg', 'turkishNeutralFinal', 'turkishFourRelegations', 'sameCalendarBudget', 'packRoundTrip', 'oldModelPreserved', 'actualPromotionMatches', 'ordinaryTableUnaffected', 'portugalPlayoffTab', 'portugueseReserveZones', 'turkeyPlayoffTab', 'turkeyQualificationZones')),
      "group-progress-18411-tests.json": ("18.411.0",('ok', 'staleCounterRecovered', 'deduplicatedLedger', 'playedScoresPreserved', 'pendingGamesRescheduled', 'noDuplicateKnockout', 'freshGroupCounts', 'saveResumeAt140', 'conflictingScoreRejected', 'annualRecovered', 'realVacationAdvance', 'authoritativeManualSync')),
      "europe-standings-18410-tests.json": ("18.410.0",('ok', 'fiveLeagues', 'regularRounds', 'englandSevenFixtures', 'germanBarrages', 'franceLadder', 'spainPlayoff', 'italyPlayoff', 'balancedMovement', 'packedSave', 'legacyUntouched', 'noSameDayDuplicate', 'realMatchEngine', 'regularStatsPreserved', 'separatePlayoffScorers', 'singleTableProportion', 'twoGroupProportion', 'headerAlignment', 'mobileInternalScroll', 'brazilMlsUnchanged', 'europePlayoffTab', 'calendarDatesReused', 'calendarBudget2026And2027')),
      "missing-clubs-18409-tests.json": ("18.409.0",('ok', 'desktopAndWorkerRosters', 'careerCreation', 'exactTierMembership', 'italy38Rounds', 'abbCupGroup', 'archivedAliasesExcluded', 'existingPlayerMoves', 'oldIdsPreserved', 'binaryUnchanged', 'sourceColors', 'italyThreePromotionPlaces', 'legacySaveCounts')),
      "mexico-costa-rica-18408-tests.json": ("18.408.0",('ok', 'calendar2026', 'calendar2027', 'atlanteTopTier', 'mexico17Rounds', 'noPlayIn', 'mexicoReseeding', 'seededAggregateTie', 'crc18Rounds', 'crcDirectTitle', 'crcGrandFinal', 'annualOnlyRegularPoints', 'movementQuotas', 'mexicoSixContinentalSlots', 'crcQualificationPriority', 'fourTitlesArchived', 'noGenericCup', 'legacySchedulePreserved', 'packedModel', 'workerSnapshotCompact', 'realMatchEngine', 'aggregateWinner', 'scorersNotDuplicated', 'annualPointsPreserved', 'actualAuditStable', 'sharedCupCards', 'independentTournaments', 'grandFinalUI', 'annualTableUI', 'resultsNavigation')),
      "bolivia-chile-18407-tests.json": ("18.407.0",('ok', 'calendar2026', 'calendar2027', 'annual30Rounds', 'boliviaInterseries', 'boliviaKnockout', 'boliviaRetention', 'chile2026Semifinals', 'chile2027Quarterfinals', 'chileTitlePlayoff', 'chileContinentalPlayoff', 'continentalSlots', 'championsArchived', 'legacySchedulePreserved', 'packedModel', 'workerSnapshotCompact', 'realMatchEngine', 'aggregateWinner', 'scorersNotDuplicated', 'annualPointsPreserved', 'actualAuditStable', 'sharedCupCards', 'independentTournaments', 'cupGroupsUI', 'annualTableUI', 'resultsNavigation')),
      "andean-leagues-18406-tests.json": ("18.406.0",('ok', 'calendar2026', 'calendar2027', 'peru34Rounds', 'peruTitleSeedCases', 'peruDirectChampion', 'ecuador2026ThreeGroups', 'ecuador2027Repechage', 'ecuador2027LeagueCup', 'seededDrawAdvancement', 'continentalSlots', 'championsArchived', 'legacySchedulePreserved', 'packedModel', 'workerSnapshotCompact', 'groupRelegationOrder', 'realMatchEngine', 'aggregateWinner', 'scorersNotDuplicated', 'annualPointsPreserved', 'actualAuditStable', 'sharedCupCards', 'independentTournaments', 'ecuadorGroupsUI', 'annualTableUI', 'resultsNavigation')),
      "rio-plata-leagues-18405-tests.json": ("18.405.0",('ok', 'calendar2026', 'calendar2027', 'paraguay44Rounds', 'uruguay37RegularRounds', 'homeAwayReversed', 'groups2026', 'groups2027', 'titleTieBreak', 'directTitle', 'continentalSlots', 'sixTitlesArchived', 'noFakeAnnualTitle', 'rollingRelegation', 'legacySchedulePreserved', 'packedModel', 'workerSnapshotCompact', 'headToHead', 'realMatchEngine', 'aggregateWinner', 'scorersNotDuplicated', 'regularOnlyForRelegation', 'actualAuditStable', 'sharedCupCards', 'independentTournaments', 'uruguayGroupsUI', 'annualTableUI', 'resultsNavigation')),
      "colombia-tournaments-18404-tests.json": ("18.404.0",('ok', 'calendar2026', 'calendar2027', 'colombiaDatesRetained', 'legacyTrimPreserved', 'reversedHomeAway', 'derbyRound', 'seededKnockout', 'quadrangularGroups', 'groupHeadHomeLast', 'aggregateWinner', 'reclassificationAllPhases', 'twoChampionsArchived', 'noFakeAnnualTitle', 'rollingRelegation', 'legacySchedulePreserved', 'packedModel', 'continentalChampions', 'continentalSlotsAndCupPriority', 'seasonContinuationWithHistory', 'realMatchEngine', 'scorersNotDuplicated', 'regularOnlyForRelegation', 'workerSnapshotCompact', 'actualAuditStable', 'sharedCupBracket', 'independentSemesters', 'quadrangularUI', 'annualTableUI', 'resultsNavigation')),
      "split-bracket-18403-tests.json": ("18.403.0",("ok","sameCupRenderer","fullPlaceholderTree","connectedMirroredGeometry","singleLegScores","actualTieDetailsScope","fixedEngineCrossovers","periodIsolation","readOnlyModel","venezuelaTwoLegBracket","oldCupPreserved")),
      "south-america-formats-18402-tests.json": ("18.402.0", ('ok', 'calendar2026', 'calendar2027', 'roundRobin182', 'quadrangular48', 'correctTwoLegKnockout', 'absoluteAggregateWinner', 'championsArchived', 'compactCalendar', 'legacyPreserved', 'packedModel', 'annualRegularOnly', 'continentalChampionPriority', 'actualRegularMatch', 'actualQuadrangularMatch', 'actualTwoLegFinal', 'scorerNoDoubleCount', 'annualPointsPreserved', 'liveSnapshotCompact', 'actualHumanAuditPreserved', 'argentinaMlsHeader', 'bracketSeparated', 'resultsNavigation', 'noDuplicateHeader', 'venezuelaQuadUI', 'annualTableUI')),
      "argentina-tournaments-18401-tests.json": ("18.401.0",('ok', 'fullCalendar2026', 'officialGroupMembership', 'officialInterzonalPairs', 'continentalChampionsReserved', 'bothZoneChampionships', 'annualTable', 'exactKnockoutBracket', 'balancedHomeAway', 'legacyCalendarPreserved', 'oldRepairDoesNotPollute', 'packedModelPreserved', 'announcedCalendar2027', 'noCalendarOverflow', 'actualMatchEngine', 'actualKnockoutEngine', 'playoffsDoNotAddAnnualPoints', 'scorerBucketsNoDoubleCount', 'userLeagueAuditPreserved', 'actualLeagueRenderer', 'phaseButtonsClicked', 'annualTableUi', 'finalScoreUi', 'distinctHistoricalLabels', 'compactWorkerSnapshot')),
      "club-update-18400-tests.json": ("18.400.0",("ok","calendarExecuted","exactArgentinaVenezuela","sameSaveCalendarLimit","firstTierMovementQuotas","alternateLanguageVerified","playerFailureIndependent","actualSingleClubButton","forcedFreshNetwork","coachMovedExistingIdentity","nationalityCorrected","actualIndexedDBTransaction","actualReloadPreserved","undoPreserved","playersUnmodified","partialNotSuccess","repeatIdempotent","forgedOfficialRejected","realBundledBase","officialExpiry","offlineCoachTransfer","playerDataPreserved","idempotent","forgedObservationRejected")),
      "club-identity-18399-tests.json": ("18.399.0",("ok","realCalendarExecuted","noArchivedFixtures","exactFirstTierMembership","oldSaveCountsAccepted","closedMlsPreserved","promotionCounts","allIdsPreserved","explicitReviewedPairs","noNewFabricatedClubs","existingRosterReused","untouchedRosterBinary","unresolvedIdentityPairsPreserved")),
      "club-visuals-loan-vacation-18398-tests.json": ("18.398.0",("ok","actualVacationEngine","affordabilityBoundary","prunesInsolvent","acceptValidRemaining","seenDoesNotInterrupt","settingsRespected","syncAndAsync","dismissalPreserved","all60Palettes","legacyPaletteRepair","manualOverridesPreserved","all60OfflineCrestsDecoded","actualReturnHook","onlyAfterFullReturn","staleCardRemovedOnClick","validOfferAcceptedThroughRealClick","seenPersisted","workerStopConditionVerified")),
      "competition-pyramid-18397-tests.json": ("18.397.0",("ok","completeCatalogCalendar","actualRoundRobin","exactBrazilGroups","originalIdsPreserved","smallLeagueProgression","closedMlsMovement","legacySingletonAtSeasonSetup","actualNewCalendar","seasonRostersPrebuilt","crestsOffline")),
      "loan-offer-round-18396-tests.json": ("18.396.0",("ok","actualPostRoundHook","originalTransferPriority","offersBeforeNextFrame","readFlagSurvivesPackedReload","noRepeatedSeenOffer","newOffersOnly","acceptRejectThroughRealClicks","decisionDeferredWithoutLoss","manualInbox","settingRespected")),
      "player-loans-18395-tests.json": ("18.395.0",("ok","originalEngineExecuted","salarySplitExact","packedLoanData","noDuplicateOrLostPlayer","automaticReturnAndDismissedManager","offerAcceptReject","borrowFromAI","mainGameScriptSyntax")),
      "player-loans-ui-18395-tests.json": ("18.395.0",("ok","originalClickDispatch","listingAcceptance","borrowing","activeManagerRendered")),
      "career-start-preview-18394-tests.json": ("18.394.0",("ok","actualGameSource","originalClickAndChangeHandlers","clickClubToNationalImmediate","changedNationalFlagAndName","emptySelectionClearsCard","switchBackRestoresClub","freePlanStillCannotStartNational")),
    }
    for name,(version,fields) in gates.items():
        r=read_json(root/name)
        require(r.get("version")==version and r.get("sourceSha256")==digest and all(r.get(k) is True for k in fields),
                "Missing final-source test: "+name)
    r=read_json(root/"desktop-version-18435-install.json")
    require(r.get("version")==VERSION and all(r.get(k) is True for k in
        ("ok","signedUpdaterTrustPreserved","updaterEndpointUnchanged","nativeAppIdentityUnchanged","localRosterIdentityUnchanged")),"Updater trust gate missing")
    install=read_json(root/"windows-icon-18406-install.json")
    native=read_json(root/"windows-icon-18406-tests.json")
    icon_sha="860239855f77a2853d5226fee172a663d4fedbf654fa4c67e831c60934c1ef8d"
    require(install.get("version")=="18.406.0" and native.get("version")=="18.406.0" and
            all(install.get(x) is True for x in ("ok","originalArtworkVerified","sixNativeResolutions")) and
            all(native.get(x) is True for x in ("ok","compiledNativeIconVerified","sixNativeResolutions")) and
            install.get("icoSha256")==native.get("icoSha256")==icon_sha and
            sha_file(root/"src-tauri/icons/icon.ico")==icon_sha,"Native Windows icon verification missing")
    return digest

def prepare(root,key):
    digest=verify_candidate_reports(root)
    cfg=read_json(root/"src-tauri/tauri.conf.json")
    require(cfg.get("version")==VERSION and cfg.get("plugins",{}).get("updater",{}).get("endpoints")==[FEED],"Invalid native updater version or URL")
    out=root/"artifacts"
    require(out.is_dir(),"Missing build artifact directory")
    files=[p for p in (root/"src-tauri/target/release/bundle/nsis").glob("*.exe") if p.with_name(p.name+".sig").is_file()]
    require(len(files)==1,"Expected exactly one signed NSIS installer")
    exe=files[0];size=exe.stat().st_size;expected=sha_file(exe)
    require(40_000_000<=size<=200_000_000,"Unexpected signed installer size")
    with exe.open("rb") as f:require(f.read(2)==b"MZ","Installer is not an EXE")
    sig=exe.with_name(exe.name+".sig").read_text(encoding="utf-8-sig").strip()
    require(32<=len(sig)<=16384 and bool(base64.b64decode(sig,validate=True)),"Invalid updater signature")
    shutil.copyfile(exe,out/EXE)
    (out/(EXE+".sig")).write_bytes((sig+"\n").encode("utf8"))
    subprocess.run(["cargo","run","--release","--quiet","--manifest-path",".github/tools/derive_tauri_pubkey/Cargo.toml",
                    "--","verify",str(key),str(out/EXE),str(out/(EXE+".sig"))],check=True,timeout=180)
    manifest={"version":VERSION,"notes":"18.435: Salvamentos e sincronização com serialização otimizada; preservação incremental de saves independentes e carregamento com menos alocações, mantendo dados e históricos.",
              "platforms":{"windows-x86_64":{"signature":sig,"url":BASE+EXE}}}
    write_json(out/"latest.json",manifest)
    (out/"SHA256SUMS-18435.txt").write_bytes((expected+"  "+EXE+"\n").encode("ascii"))
    receipt={"ok":True,"version":VERSION,"candidateRun":os.environ["GITHUB_RUN_ID"],"candidateCommit":os.environ["GITHUB_SHA"],
             "sourceSha256":digest,"installerSha256":expected,"installerBytes":size,
             "candidateAllMandatoryChecksPassed":True,"originalSignatureVerified":True}
    write_json(out/"candidate-provenance-18435.json",receipt)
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
    q=urllib.request.Request(url,headers={"User-Agent":"FutBR-Verified-Release-Promotion/18.402",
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
    out=root/"artifacts";receipt=read_json(out/"candidate-provenance-18435.json")
    require(receipt.get("ok") is True and receipt.get("candidateCommit")==os.environ["GITHUB_SHA"] and receipt.get("candidateRun")==os.environ["GITHUB_RUN_ID"] and receipt.get("sourceSha256")==verify_candidate_reports(root),"Missing same-run verified candidate provenance")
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
        require(before==manifest_bytes,f"Version {VERSION} already exists with different metadata; refusing overwrite")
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
    if mode=="prepare":prepare(Path(root).resolve(),Path(sys.argv[3]).resolve())
    elif mode=="publish":publish(Path(root).resolve(),Path(sys.argv[3]).resolve())
    else:raise SystemExit(f"usage: {Path(__file__).name} prepare|publish <workdir> [key]")

