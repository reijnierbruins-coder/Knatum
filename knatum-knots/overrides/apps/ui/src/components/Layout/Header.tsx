import clsx from 'clsx'
import {cn} from '@/lib/utils'
import ConnectionDetails from '@/components/ConnectionDetails'
import {useBitcoindVersion} from '@/hooks/useBitcoind'

export default function Header({className}: {className?: string}) {
	const {data: version, isLoading, isError} = useBitcoindVersion()
	const placeholder = 'Bitcoin Knots'
	const cleanedVersion = version?.version?.replace(/^v/i, '')
	const fullVersionString = `${placeholder} ${cleanedVersion ?? ''}`
	const heading = 'Knatum Bitcoin Node'

	return (
		<header className={cn('flex items-end md:items-center justify-between mb-6 md:mb-8 w-full', className)}>
			<div className='flex flex-row items-center gap-2.5 md:gap-3.5'>
				<img src='/knatum-assets/logos/knots.jpg' alt='Knettermans Knots logo' className='w-[50px] md:w-[60px] h-[50px] md:h-[60px] shrink-0 rounded-lg object-contain' />
				<div>
					<h1 className='font-outfit text-[22px] md:text-[28px] font-[400] bg-text-gradient bg-clip-text text-transparent leading-none pb-1'>{heading}</h1>
					<p className='text-[14px] md:text-[16px] leading-none font-[400] text-white/35'>
						<span className={clsx('inline-block transition-opacity duration-500 ease-in-out', isLoading ? 'opacity-0 select-none' : 'opacity-100')}>
							{isLoading || isError ? placeholder : fullVersionString}
						</span>
					</p>
				</div>
			</div>
			<div><ConnectionDetails /></div>
		</header>
	)
}
